
from sqlalchemy.orm import Session

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.core.config import settings
from app.rag.document_loader import DocumentLoader
from app.rag.text_splitter import TextSplitter
from app.rag.embedding_service import EmbeddingService
from app.rag.vector_store import VectorStore


class RAGService:

    def __init__(self):
        self.document_loader = DocumentLoader()
        self.text_splitter = TextSplitter()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            max_retries=2,
            timeout=60,
        )

    # Processes and stores an uploaded requirements document.
    def ingest_document(
        self,
        db: Session,
        file_bytes: bytes,
        filename: str,
    ) -> dict:

        from uuid import uuid4

        document_id = str(uuid4())

        documents = self.document_loader.load(
            file_bytes,
            filename,
        )

        chunks = self.text_splitter.split(documents)

        embeddings = self.embedding_service.embed_documents(
            [chunk.page_content for chunk in chunks]
        )

        self.vector_store.add_documents(
            db=db,
            documents=chunks,
            embeddings=embeddings,
            document_id=document_id,
        )

        return {
            "document_id": document_id,
            "filename": filename,
            "total_chunks": len(chunks),
            "status": "success",
        }

    
    # Retrieves relevant context using document-scoped hybrid search.
    def retrieve_context(
        self,
        db: Session,
        question: str,
        top_k: int = 5,
        document_id: str | None = None,
    ):
        query_embedding = self.embedding_service.embed_query(question)

        return self.vector_store.hybrid_search(
            db=db,
            query=question,
            query_embedding=query_embedding,
            top_k=top_k,
            document_id=document_id,
        )


    
    # Generates an answer grounded in the selected requirement documents.
    def answer_question(
        self,
        db: Session,
        question: str,
        top_k: int = 5,
        document_id: str | None = None,
    ) -> dict:

        retrieved_docs = self.retrieve_context(
            db=db,
            question=question,
            top_k=top_k,
            document_id=document_id,
        )

        if not retrieved_docs:
            return {
                "answer": (
                    "I couldn't find relevant information "
                    "in the selected documents."
                ),
                "citations": [],
            }

        context = "\n\n".join(
            f"Source: {doc.metadata.get('source', 'Unknown')}\n"
            f"Page: {doc.metadata.get('page', 'N/A')}\n"
            f"Content: {doc.page_content}"
            for doc in retrieved_docs
        )

        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """You are TestPilot AI, a QA requirements assistant.

Answer questions using only the supplied document context.
Do not invent requirements or assume missing information.
If the context does not contain the answer, clearly say so.
Do not combine requirements from different documents.
Include source filenames when explaining your answer."""
            ),
            (
                "human",
                "Question: {question}\n\nDocument Context:\n{context}",
            ),
        ])

        chain = prompt | self.llm | StrOutputParser()

        answer = chain.invoke({
            "question": question,
            "context": context,
        })

        citations = [
            {
                "source": doc.metadata.get("source", "Unknown"),
                "page": doc.metadata.get("page"),
                "chunk_index": doc.metadata.get("chunk_index"),
                "document_id": doc.metadata.get("document_id"),
            }
            for doc in retrieved_docs
        ]

        return {
            "answer": answer,
            "citations": citations,
        }
