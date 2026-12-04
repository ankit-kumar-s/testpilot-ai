
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db
from app.services.rag_service import RAGService


router = APIRouter()
logger = logging.getLogger(__name__)

rag_service = RAGService()

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    filename = Path(file.filename or "upload").name
    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, TXT and Markdown files are supported.",
        )

    file_bytes = file.file.read(MAX_FILE_SIZE + 1)

    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB limit.",
        )

    upload_path = None

    try:
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        result = rag_service.ingest_document(
            db=db,
            file_bytes=file_bytes,
            filename=filename,
        )

        upload_path = upload_dir / f"{result['document_id']}{extension}"
        upload_path.write_bytes(file_bytes)

        return result

    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        db.rollback()

        if upload_path and upload_path.exists():
            upload_path.unlink()

        logger.exception("Document ingestion failed")

        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed. Please try again.",
        )

    finally:
        file.file.close()


@router.get("/list")
def list_documents(
    db: Session = Depends(get_db),
):
    try:
        result = db.execute(
            text("""
                SELECT
                    document_id,
                    source,
                    COUNT(*) AS total_chunks
                FROM document_chunks
                GROUP BY document_id, source
                ORDER BY source
            """)
        ).mappings().all()

        return {
            "documents": [
                {
                    "document_id": str(row["document_id"]),
                    "filename": row["source"],
                    "total_chunks": row["total_chunks"],
                }
                for row in result
            ]
        }

    except Exception:
        logger.exception("Document listing failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve uploaded documents.",
        )
