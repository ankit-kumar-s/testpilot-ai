
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database.connection import get_db
from app.rag.vector_store import check_vector_extension


app = FastAPI(
    title="TestPilot AI",
    description="AI-powered Quality Engineering Platform",
    version="0.1.0",
)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": "TestPilot AI",
        "version": "0.1.0",
    }


@app.get("/health/database")
def database_health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1")) #It executes an actual SQL query against PostgreSQL.

        return {
            "status": "healthy",
            "database": "PostgreSQL",
            "connection": "successful",
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Database connection failed: {str(error)}",
        )


@app.get("/health/vector")
def vector_health_check(db: Session = Depends(get_db)):
    if check_vector_extension(db):
        return {
            "status": "healthy",
            "database": "PostgreSQL",
            "extension": "pgvector",
            "connection": "successful",
        }

    raise HTTPException(
        status_code=503,
        detail="pgvector extension is not enabled",
    )
