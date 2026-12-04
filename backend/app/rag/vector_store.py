from sqlalchemy import text
from sqlalchemy.orm import Session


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