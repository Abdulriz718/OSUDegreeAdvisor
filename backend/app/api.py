import json
import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import settings
from app.schemas import ChatRequest, Course, EligibilityRequest, EligibilityResult
from app.services import answers, search
from app.services.prereqs import Student

router = APIRouter(prefix="/api/v1")


def to_code(text: str) -> str:
    """'cse-3902', '3902' and 'CSE3902' all mean 'CSE 3902'."""
    match = re.fullmatch(r"\s*([A-Za-z]*)[\s-]*(\d{4}(?:\.\d{2})?[Hh]?)\s*", text)
    if not match:
        raise HTTPException(422, f"'{text}' is not a course number. Try something like CSE 2221 or Math 1151.")
    return f"{(match.group(1) or 'CSE').upper()} {match.group(2).upper()}"


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "courses": len(search.known_courses()),
        "answers": settings.LLM_MODEL if settings.llm_enabled else "catalog text only (no LLM configured)",
    }


@router.post("/chat")
def chat(request: ChatRequest) -> dict:
    """The whole answer at once. The web app uses /chat/stream."""
    events = list(answers.stream_answer(request))
    text = "".join(e["content"] for e in events if e["type"] == "token")
    return {"answer": text, **{k: v for e in (events[0], events[-1]) for k, v in e.items() if k != "type"}}


@router.post("/chat/stream")
def chat_stream(request: ChatRequest) -> StreamingResponse:
    def events():
        try:
            for event in answers.stream_answer(request):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception:
            answers.logger.exception("chat failed")
            yield f"data: {json.dumps({'type': 'error', 'message': 'Something went wrong. Please try again.'})}\n\n"

    # no-transform stops proxies from compressing, and so buffering, the stream.
    headers = {"Cache-Control": "no-cache, no-transform"}
    return StreamingResponse(events(), media_type="text/event-stream", headers=headers)


@router.post("/eligibility")
def eligibility(request: EligibilityRequest) -> EligibilityResult:
    code = to_code(request.course)
    student = Student({to_code(c) for c in request.completed}, {to_code(c) for c in request.in_progress}, request.major)
    result = answers.eligibility(code, student)
    if not result:
        raise HTTPException(404, f"{code} is not in the current CSE catalog.")
    return result


def _course(document: search.Document) -> Course:
    return Course(code=document.code, title=document.title, description=document.content, url=document.url, **document.meta)


@router.get("/courses")
def courses(level: int | None = None, specialization: str | None = None) -> list[Course]:
    allowed = search.specializations().get(specialization, []) if specialization else None
    return [
        _course(d) for d in search.get_courses(allowed)
        if level is None or d.code.split()[1][0] == str(level)[0]
    ]


@router.get("/courses/{code}")
def course(code: str) -> Course:
    found = search.get_courses([to_code(code)])
    if not found:
        raise HTTPException(404, f"{to_code(code)} is not in the current CSE catalog.")
    return _course(found[0])
