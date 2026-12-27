from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class CourseFilter(BaseModel):
    min_level: int | None = None
    max_level: int | None = None
    specialization: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = []
    filters: CourseFilter = CourseFilter()


class Source(BaseModel):
    number: int
    kind: Literal["course", "degree"]
    code: str
    title: str
    url: str
    snippet: str


class EligibilityRequest(BaseModel):
    course: str = Field(max_length=20)
    completed: list[str] = Field(default=[], max_length=100)
    in_progress: list[str] = Field(default=[], max_length=20)
    major: str | None = "CSE"


class EligibilityResult(BaseModel):
    course: str
    title: str
    status: Literal["eligible", "conditional", "not_eligible"]
    missing: list[str]
    blocked: list[str]
    conditions: list[str]
    prereq_text: str


class Course(BaseModel):
    code: str
    title: str
    credit_hours: float
    description: str
    prereq_text: str
    prereq_rule: str | None
    terms_listed: list[str]
    url: str
