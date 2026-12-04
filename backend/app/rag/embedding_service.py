
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.config import settings


class EmbeddingService:

    def __init__(self):
        self.document_embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            google_api_key=settings.GOOGLE_API_KEY,
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=768,
        )

        self.query_embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            google_api_key=settings.GOOGLE_API_KEY,
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=768,
        )

    # Generates embeddings for document chunks.
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        return self.document_embeddings.embed_documents(texts)

    # Generates an embedding for a user search query.
    def embed_query(self, query: str) -> list[float]:
        if not query.strip():
            raise ValueError("Query cannot be empty")

        return self.query_embeddings.embed_query(query)
