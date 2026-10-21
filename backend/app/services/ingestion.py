import json
import logging
from pathlib import Path
from typing import List, Dict, Any

from app.db.session import SessionLocal, init_db
from app.models.course import CourseDocumentChunk
from app.services.embeddings import embedding_service

logger = logging.getLogger(__name__)


class IngestionService:
    """Parses and ingests structured course catalog & degree requirements into vector store."""

    def __init__(self):
        self.data_dir = Path(__file__).resolve().parent.parent.parent.parent / "data" / "processed"

    def load_courses_data(self) -> List[Dict[str, Any]]:
        course_file = self.data_dir / "cse_courses.json"
        if not course_file.exists():
            raise FileNotFoundError(f"Course catalog file not found: {course_file}")
        with open(course_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_degree_requirements(self) -> List[Dict[str, Any]]:
        req_file = self.data_dir / "degree_requirements.json"
        if not req_file.exists():
            raise FileNotFoundError(f"Degree requirements file not found: {req_file}")
        with open(req_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def extract_course_level(self, code: str) -> int:
        parts = code.strip().split()
        if len(parts) >= 2 and parts[1][:4].isdigit():
            return int(parts[1][:4])
        return 0

    def prepare_course_chunks(self, course: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Splits a course into structured chunks with attached metadata."""
        code = course["code"]
        title = course["title"]
        credits = course.get("credit_hours", 3.0)
        level = self.extract_course_level(code)
        prereqs = course.get("prerequisites", [])
        prereq_expr = course.get("prerequisite_expression", ", ".join(prereqs))
        offered = course.get("typically_offered", [])
        specializations = course.get("specializations", [])
        url = course.get("url", f"https://cse.osu.edu/courses/{code.lower().replace(' ', '-')}")

        chunks = []

        # Chunk 1: Course Overview and Description
        overview_text = (
            f"Course: {code} - {title}\n"
            f"Credit Hours: {credits}\n"
            f"Typically Offered: {', '.join(offered) if offered else 'Autumn, Spring'}\n"
            f"Applicable Tracks/Specializations: {', '.join(specializations) if specializations else 'Elective'}\n"
            f"Description: {course['description']}"
        )
        chunks.append({
            "source_type": "course_catalog",
            "course_code": code,
            "course_level": level,
            "title": f"{code}: {title}",
            "credit_hours": credits,
            "content": overview_text,
            "metadata_json": {
                "chunk_type": "overview",
                "prerequisites": prereqs,
                "prerequisite_expression": prereq_expr,
                "typically_offered": offered,
                "specializations": specializations,
                "url": url
            }
        })

        # Chunk 2: Prerequisite & Corequisite Rules
        prereq_text = (
            f"Prerequisites for {code} ({title}):\n"
            f"Required Prerequisite Courses: {prereq_expr}\n"
            f"Detailed List: {', '.join(prereqs) if prereqs else 'None'}\n"
            f"Major Enrollment Requirement: Enrollment in CSE, CIS, or approved engineering major.\n"
            f"Description Context: {course['description']}"
        )
        chunks.append({
            "source_type": "course_catalog",
            "course_code": code,
            "course_level": level,
            "title": f"{code} Prerequisites: {title}",
            "credit_hours": credits,
            "content": prereq_text,
            "metadata_json": {
                "chunk_type": "prerequisites",
                "prerequisites": prereqs,
                "prerequisite_expression": prereq_expr,
                "url": url
            }
        })

        return chunks

    def prepare_degree_requirement_chunks(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """Prepares degree requirement chunks."""
        category = doc["category"]
        title = doc["title"]
        content = doc["content"]
        metadata = doc.get("metadata", {})
        url = doc.get("url", "https://advising.engineering.osu.edu")

        full_content = (
            f"Document: {category} - {title}\n"
            f"Details: {content}\n"
            f"Metadata: {json.dumps(metadata)}"
        )

        return {
            "source_type": "degree_checklist",
            "course_code": metadata.get("core_track_course", None),
            "course_level": None,
            "title": f"{category}: {title}",
            "credit_hours": None,
            "content": full_content,
            "metadata_json": {
                **metadata,
                "url": url
            }
        }

    def ingest_all(self) -> int:
        """Run full ingestion pipeline and load all chunks into database."""
        init_db()
        db = SessionLocal()

        try:
            # Clear existing chunks for clean reload
            db.query(CourseDocumentChunk).delete()
            db.commit()

            courses = self.load_courses_data()
            degree_reqs = self.load_degree_requirements()

            all_chunks = []

            for course in courses:
                all_chunks.extend(self.prepare_course_chunks(course))

            for req in degree_reqs:
                all_chunks.append(self.prepare_degree_requirement_chunks(req))

            print(f"Embedding and storing {len(all_chunks)} document chunks...")

            for i, chunk_data in enumerate(all_chunks, start=1):
                # Generate embedding
                vector = embedding_service.get_embedding(chunk_data["content"])

                chunk = CourseDocumentChunk(
                    source_type=chunk_data["source_type"],
                    course_code=chunk_data["course_code"],
                    course_level=chunk_data["course_level"],
                    title=chunk_data["title"],
                    credit_hours=chunk_data["credit_hours"],
                    content=chunk_data["content"],
                    metadata_json=chunk_data["metadata_json"],
                    embedding=vector
                )
                db.add(chunk)

                if i % 10 == 0 or i == len(all_chunks):
                    db.commit()
                    print(f"  Ingested {i}/{len(all_chunks)} chunks...")

            db.commit()
            total_count = db.query(CourseDocumentChunk).count()
            print(f"Successfully ingested {total_count} chunks into database.")
            return total_count

        finally:
            db.close()


ingestion_service = IngestionService()
