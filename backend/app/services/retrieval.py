import math
import re
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import SessionLocal, IS_POSTGRES
from app.models.course import CourseDocumentChunk
from app.schemas.chat import Citation
from app.services.embeddings import embedding_service


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two float vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class RetrievalService:
    """Hybrid vector + metadata retrieval engine for course catalog and degree requirements."""

    def __init__(self):
        pass

    def extract_course_codes_from_query(self, query: str) -> List[str]:
        """Detect course codes like 'CSE 3902', 'cse 2221', 'math 1151' mentioned in query."""
        pattern = r"\b(cse|math|stat|engr)\s*(\d{4}[a-z]?)\b"
        matches = re.findall(pattern, query, re.IGNORECASE)
        found = []
        for dept, num in matches:
            code = f"{dept.upper()} {num.upper()}"
            if code not in found:
                found.append(code)
        return found

    def search(
        self,
        query: str,
        db: Optional[Session] = None,
        top_k: int = 5,
        course_code: Optional[str] = None,
        min_level: Optional[int] = None,
        max_level: Optional[int] = None,
        source_type: Optional[str] = None
    ) -> List[Tuple[CourseDocumentChunk, float]]:
        """Perform hybrid retrieval combining metadata filters and vector similarity."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True

        try:
            query_vector = embedding_service.get_embedding(query)
            detected_codes = self.extract_course_codes_from_query(query)

            # Start SQLAlchemy query
            q = db.query(CourseDocumentChunk)

            # Apply metadata filters
            if course_code:
                q = q.filter(CourseDocumentChunk.course_code == course_code.upper())
            if source_type:
                q = q.filter(CourseDocumentChunk.source_type == source_type)
            if min_level is not None:
                q = q.filter(CourseDocumentChunk.course_level >= min_level)
            if max_level is not None:
                q = q.filter(CourseDocumentChunk.course_level <= max_level)

            chunks = q.all()
            if not chunks:
                return []

            scored_chunks: List[Tuple[CourseDocumentChunk, float]] = []

            for chunk in chunks:
                base_sim = 0.0
                if chunk.embedding:
                    base_sim = cosine_similarity(query_vector, chunk.embedding)

                # Metadata keyword boost
                boost = 0.0
                chunk_code = (chunk.course_code or "").upper()
                for code in detected_codes:
                    if chunk_code == code:
                        boost += 0.35
                    elif code in (chunk.content or "").upper():
                        boost += 0.15

                # Exact title / content token matches
                q_lower = query.lower()
                if "prereq" in q_lower and chunk.metadata_json and chunk.metadata_json.get("chunk_type") == "prerequisites":
                    boost += 0.20
                if "elective" in q_lower or "track" in q_lower or "specialization" in q_lower:
                    if chunk.source_type == "degree_checklist":
                        boost += 0.20

                total_score = base_sim + boost
                scored_chunks.append((chunk, total_score))

            # Sort descending by composite score
            scored_chunks.sort(key=lambda x: x[1], reverse=True)
            return scored_chunks[:top_k]

        finally:
            if close_db:
                db.close()

    def chunks_to_citations(self, scored_chunks: List[Tuple[CourseDocumentChunk, float]]) -> List[Citation]:
        """Convert retrieved chunks into user-facing Citation objects."""
        citations = []
        seen_titles = set()

        for chunk, score in scored_chunks:
            if chunk.title in seen_titles:
                continue
            seen_titles.add(chunk.title)

            metadata = chunk.metadata_json or {}
            url = metadata.get("url")
            if not url:
                if chunk.course_code:
                    clean_code = chunk.course_code.lower().replace(" ", "-")
                    url = f"https://cse.osu.edu/courses/{clean_code}"
                else:
                    url = "https://advising.engineering.osu.edu"

            # Create clean snippet
            snippet_lines = [line for line in chunk.content.split("\n") if line.strip()]
            snippet = "\n".join(snippet_lines[:3])

            citations.append(Citation(
                title=chunk.title,
                course_code=chunk.course_code,
                source_type=chunk.source_type,
                url=url,
                snippet=snippet
            ))

        return citations

    def get_prerequisites_for_course(self, course_code: str, db: Optional[Session] = None) -> Optional[Dict[str, Any]]:
        """Look up structured prerequisite rules for a given course code."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True

        try:
            chunks = db.query(CourseDocumentChunk).filter(
                CourseDocumentChunk.course_code == course_code.upper()
            ).all()

            for chunk in chunks:
                if chunk.metadata_json and chunk.metadata_json.get("chunk_type") == "prerequisites":
                    return {
                        "course_code": chunk.course_code,
                        "title": chunk.title,
                        "prerequisites": chunk.metadata_json.get("prerequisites", []),
                        "prerequisite_expression": chunk.metadata_json.get("prerequisite_expression", ""),
                        "url": chunk.metadata_json.get("url")
                    }

            return None
        finally:
            if close_db:
                db.close()


retrieval_service = RetrievalService()
