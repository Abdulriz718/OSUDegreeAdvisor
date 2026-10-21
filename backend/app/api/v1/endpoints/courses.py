from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.course import CourseDocumentChunk
from app.schemas.course import CourseBase, CourseDetail, CourseListResponse
from app.services.ingestion import ingestion_service

router = APIRouter()


@router.get("", response_model=CourseListResponse)
async def list_courses(
    department: Optional[str] = Query(default="CSE", description="Filter by department"),
    level: Optional[int] = Query(default=None, description="Course level prefix, e.g. 2000, 3000, 5000"),
    specialization: Optional[str] = Query(default=None, description="Filter by track/specialization"),
    db: Session = Depends(get_db)
) -> CourseListResponse:
    """List and filter courses by department, level, or specialization track."""
    query = db.query(CourseDocumentChunk).filter(
        CourseDocumentChunk.source_type == "course_catalog"
    )

    if department:
        query = query.filter(CourseDocumentChunk.course_code.like(f"{department.upper()}%"))

    if level:
        query = query.filter(
            CourseDocumentChunk.course_level >= level,
            CourseDocumentChunk.course_level <= level + 999
        )

    chunks = query.all()

    # Deduplicate by course code and extract course overview metadata
    seen = {}
    for c in chunks:
        meta = c.metadata_json or {}
        if meta.get("chunk_type") != "overview":
            continue
        if c.course_code not in seen:
            specs = meta.get("specializations", [])
            if specialization:
                if not any(specialization.lower() in s.lower() for s in specs):
                    continue

            seen[c.course_code] = CourseBase(
                code=c.course_code,
                title=c.title.split(": ", 1)[-1] if ": " in c.title else c.title,
                credit_hours=c.credit_hours or 3.0,
                description=c.content.split("Description: ")[-1] if "Description: " in c.content else c.content,
                prerequisites=meta.get("prerequisites", []),
                typically_offered=meta.get("typically_offered", []),
                specializations=specs
            )

    items = list(seen.values())
    items.sort(key=lambda x: x.code)

    return CourseListResponse(
        total=len(items),
        items=items
    )


@router.get("/{course_code}", response_model=CourseDetail)
async def get_course_detail(course_code: str, db: Session = Depends(get_db)) -> CourseDetail:
    """Get detailed information, prerequisites, and syllabus link for a specific course."""
    normalized = course_code.replace("-", " ").strip().upper()

    chunk = db.query(CourseDocumentChunk).filter(
        CourseDocumentChunk.source_type == "course_catalog",
        CourseDocumentChunk.course_code == normalized
    ).first()

    if not chunk:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Course '{course_code}' not found in course catalog."
        )

    meta = chunk.metadata_json or {}
    return CourseDetail(
        id=chunk.id,
        code=chunk.course_code,
        title=chunk.title.split(": ", 1)[-1] if ": " in chunk.title else chunk.title,
        credit_hours=chunk.credit_hours or 3.0,
        description=chunk.content.split("Description: ")[-1] if "Description: " in chunk.content else chunk.content,
        prerequisites=meta.get("prerequisites", []),
        typically_offered=meta.get("typically_offered", []),
        specializations=meta.get("specializations", []),
        syllabus_url=meta.get("url")
    )
