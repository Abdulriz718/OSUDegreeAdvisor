from sqlalchemy import Column, Integer, String, Text, Float, JSON
from sqlalchemy.types import TypeDecorator
from pgvector.sqlalchemy import Vector
from app.db.session import Base, IS_POSTGRES
from app.core.config import settings


class EmbeddingVector(TypeDecorator):
    """Custom type that uses pgvector's Vector in PostgreSQL and JSON in SQLite."""
    impl = Vector(settings.EMBEDDING_DIMENSION) if IS_POSTGRES else JSON
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return value

    def process_result_value(self, value, dialect):
        return value


class CourseDocumentChunk(Base):
    """Stores structured chunks of course catalog and degree requirements with embeddings."""
    __tablename__ = "course_document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    source_type = Column(String(50), nullable=False, index=True)  # 'course_catalog' or 'degree_checklist'
    course_code = Column(String(20), nullable=True, index=True)   # e.g., 'CSE 3902'
    course_level = Column(Integer, nullable=True, index=True)     # e.g., 3000
    title = Column(String(255), nullable=False)
    credit_hours = Column(Float, nullable=True)
    content = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)                  # prerequisites, terms, specializations
    embedding = Column(EmbeddingVector, nullable=True)
