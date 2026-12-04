
import chromadb

from app.core.config import settings


chroma_client = chromadb.HttpClient(
    host=settings.CHROMA_HOST,
    port=settings.CHROMA_PORT,
)


def get_chroma_client():
    return chroma_client


def check_chroma_connection():
    try:
        chroma_client.heartbeat()
        return True
    except Exception:
        return False
