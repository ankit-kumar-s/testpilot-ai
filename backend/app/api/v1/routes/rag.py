
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database.connection import get_db
from app.schemas.rag_schemas import (
    RAGQuestionRequest,
    RAGAnswerResponse,
)
from app.services.rag_service import RAGService


router = APIRouter()
logger = logging.getLogger(__name__)
rag_service = RAGService()


@router.post("/ask", response_model=RAGAnswerResponse)
def ask_question(
    request: RAGQuestionRequest,
    db: Session = Depends(get_db),
):
    try:
        return rag_service.answer_question(
            db=db,
            question=request.question,
            top_k=request.top_k,
            document_id=request.document_id,
        )

    except Exception:
        logger.exception("RAG question answering failed")
        raise HTTPException(
            status_code=502,
            detail="Unable to answer the question. Please try again.",
        )
