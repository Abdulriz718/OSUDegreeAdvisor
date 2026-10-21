from typing import List, Optional
from pydantic import BaseModel, Field


class Citation(BaseModel):
    title: str = Field(..., description="Document or course title")
    course_code: Optional[str] = Field(None, description="Course code if applicable, e.g. CSE 3902")
    source_type: str = Field(..., description="Type of source, e.g. 'course_catalog' or 'degree_checklist'")
    url: Optional[str] = Field(None, description="Direct URL or reference link to official source")
    snippet: str = Field(..., description="Relevant text excerpt retrieved from the document")


class ChatMessage(BaseModel):
    role: str = Field(..., description="'user', 'assistant', or 'system'")
    content: str = Field(..., description="Message text content")


class CourseFilter(BaseModel):
    department: Optional[str] = Field("CSE", description="Department prefix, e.g. CSE")
    min_level: Optional[int] = Field(None, description="Minimum course level, e.g. 2000")
    max_level: Optional[int] = Field(None, description="Maximum course level, e.g. 5999")
    specialization: Optional[str] = Field(None, description="e.g. 'AI', 'Software Engineering'")


class ChatRequest(BaseModel):
    message: str = Field(..., description="Student's natural language question")
    history: Optional[List[ChatMessage]] = Field(default_factory=list, description="Conversation history")
    filters: Optional[CourseFilter] = Field(default=None, description="Metadata filters for hybrid retrieval")


class ChatResponse(BaseModel):
    answer: str = Field(..., description="Generated answer answering the student's question")
    citations: List[Citation] = Field(default_factory=list, description="Grounding source citations")
