from typing import List, Optional
from pydantic import BaseModel, Field


class CourseBase(BaseModel):
    code: str = Field(..., description="Course code, e.g. CSE 3902")
    title: str = Field(..., description="Course title, e.g. Interactive Systems Project")
    credit_hours: float = Field(..., description="Number of credit hours")
    description: str = Field(..., description="Course description")
    prerequisites: List[str] = Field(default_factory=list, description="List of prerequisite course codes/conditions")
    typically_offered: Optional[List[str]] = Field(default_factory=list, description="Terms offered, e.g. ['Autumn', 'Spring']")
    specializations: Optional[List[str]] = Field(default_factory=list, description="Specializations this course counts toward")


class CourseDetail(CourseBase):
    id: Optional[int] = None
    syllabus_url: Optional[str] = None


class CourseListResponse(BaseModel):
    total: int
    items: List[CourseBase]
