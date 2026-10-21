"""Database session management with pgvector and SQLite fallback support."""
import logging
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

def _create_db_engine():
    """Attempt connecting to PostgreSQL/pgvector; fallback to SQLite if PostgreSQL is unavailable."""
    # Attempt Postgres connection
    try:
        pg_engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 2}
        )
        with pg_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Successfully connected to PostgreSQL database.")
        return pg_engine, True
    except Exception as exc:
        logger.warning(
            f"Could not connect to PostgreSQL at {settings.DATABASE_URL} ({exc}). "
            "Falling back to local SQLite database for development."
        )

    # SQLite fallback
    data_dir = Path(__file__).resolve().parent.parent.parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    sqlite_url = f"sqlite:///{data_dir / 'osu_degree_advisor.db'}"
    sqlite_engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False}
    )
    return sqlite_engine, False

engine, IS_POSTGRES = _create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables and pgvector extension if on Postgres."""
    if IS_POSTGRES:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
            conn.commit()

    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency to yield database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
