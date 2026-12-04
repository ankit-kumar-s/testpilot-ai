
import json
from uuid import uuid4

from langchain_core.documents import Document
from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Session


metadata = MetaData()

document_chunks = Table(
    "document_chunks",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("document_id", UUID(as_uuid=True), nullable=False),
    Column("content", Text, nullable=False),
    Column("source", String(500), nullable=False),
    Column("chunk_index", Integer, nullable=False),
    Column("metadata_json", JSONB, nullable=False),
    Column("embedding", Vector(768), nullable=False),
)


class VectorStore:

    # Creates the required pgvector extension and chunk table.
    def initialize(self, db: Session) -> None:
        db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        metadata.create_all(bind=db.get_bind())
        db.commit()

    # Stores document chunks and their embeddings.
    def add_documents(
        self,
        db: Session,
        documents: list[Document],
        embeddings: list[list[float]],
        document_id: str | None = None,
    ) -> str:
        if len(documents) != len(embeddings):
            raise ValueError("Documents and embeddings count must match")

        document_id = document_id or str(uuid4())

        records = []

        for chunk, embedding in zip(documents, embeddings):
            records.append({
                "id": uuid4(),
                "document_id": document_id,
                "content": chunk.page_content,
                "source": chunk.metadata.get("source", "unknown"),
                "chunk_index": chunk.metadata.get("chunk_index", 0),
                "metadata_json": chunk.metadata,
                "embedding": embedding,
            })

        if records:
            db.execute(document_chunks.insert(), records)
            db.commit()

        return document_id

    # Retrieves the most semantically relevant document chunks.
    def similarity_search(
        self,
        db: Session,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[Document]:
        distance = document_chunks.c.embedding.cosine_distance(
            query_embedding
        ).label("distance")

        statement = (
            document_chunks.select()
            .add_columns(distance)
            .order_by(distance)
            .limit(top_k)
        )

        results = db.execute(statement).mappings().all()

        return [
            Document(
                page_content=row["content"],
                metadata={
                    **row["metadata_json"],
                    "source": row["source"],
                    "chunk_index": row["chunk_index"],
                    "document_id": str(row["document_id"]),
                    "similarity_score": 1 - row["distance"],
                },
            )
            for row in results
        ]


  
    # Combines semantic and keyword rankings using Reciprocal Rank Fusion.
    def hybrid_search(
        self,
        db: Session,
        query: str,
        query_embedding: list[float],
        top_k: int = 5,
        document_id: str | None = None,
    ) -> list[Document]:

        embedding_literal = (
            "[" + ",".join(map(str, query_embedding)) + "]"
        )

        statement = text("""
            WITH semantic_results AS (
                SELECT
                    id,
                    ROW_NUMBER() OVER (
                        ORDER BY embedding <=> CAST(:embedding AS vector)
                    ) AS rank
                FROM document_chunks
                WHERE (
                    CAST(:document_id AS uuid) IS NULL
                    OR document_id = CAST(:document_id AS uuid)
                )
                ORDER BY embedding <=> CAST(:embedding AS vector)
                LIMIT :candidate_k
            ),
            keyword_results AS (
                SELECT
                    id,
                    ROW_NUMBER() OVER (
                        ORDER BY ts_rank_cd(
                            to_tsvector('english', content),
                            websearch_to_tsquery('english', :query)
                        ) DESC
                    ) AS rank
                FROM document_chunks
                WHERE (
                    CAST(:document_id AS uuid) IS NULL
                    OR document_id = CAST(:document_id AS uuid)
                )
                AND to_tsvector('english', content)
                    @@ websearch_to_tsquery('english', :query)
                ORDER BY ts_rank_cd(
                    to_tsvector('english', content),
                    websearch_to_tsquery('english', :query)
                ) DESC
                LIMIT :candidate_k
            ),
            combined_results AS (
                SELECT id, 1.0 / (60 + rank) AS score
                FROM semantic_results

                UNION ALL

                SELECT id, 1.0 / (60 + rank) AS score
                FROM keyword_results
            ),
            fused_results AS (
                SELECT id, SUM(score) AS rrf_score
                FROM combined_results
                GROUP BY id
            )
            SELECT
                chunks.*,
                fused_results.rrf_score
            FROM fused_results
            JOIN document_chunks AS chunks
                ON chunks.id = fused_results.id
            ORDER BY fused_results.rrf_score DESC
            LIMIT :top_k
        """)

        results = db.execute(
            statement,
            {
                "embedding": embedding_literal,
                "query": query,
                "document_id": document_id,
                "candidate_k": max(top_k * 4, 20),
                "top_k": top_k,
            },
        ).mappings().all()

        return [
            Document(
                page_content=row["content"],
                metadata={
                    **row["metadata_json"],
                    "source": row["source"],
                    "chunk_index": row["chunk_index"],
                    "document_id": str(row["document_id"]),
                    "retrieval_score": float(row["rrf_score"]),
                },
            )
            for row in results
        ]



def check_vector_extension(db: Session) -> bool:
    result = db.execute(
        text("""
            SELECT EXISTS (
                SELECT 1
                FROM pg_extension
                WHERE extname = 'vector'
            )
        """)
    )

    return result.scalar()
