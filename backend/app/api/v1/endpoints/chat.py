import json
import asyncio
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag import rag_service

router = APIRouter()


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """Process natural language degree/course questions and return cited answers."""
    if not request.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message query cannot be empty."
        )

    try:
        response = rag_service.generate_response(request)
        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating advisory response: {str(e)}"
        )


@router.post("/stream")
async def chat_stream_endpoint(request: ChatRequest):
    """Stream advisory answers and grounding source citations via Server-Sent Events (SSE)."""
    if not request.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message query cannot be empty."
        )

    async def event_generator():
        try:
            resp = rag_service.generate_response(request)

            # Stream words with slight typing cadence
            words = resp.answer.split(" ")
            for i, word in enumerate(words):
                token = word + (" " if i < len(words) - 1 else "")
                payload = json.dumps({"type": "token", "content": token})
                yield f"data: {payload}\n\n"
                await asyncio.sleep(0.012)

            # Stream grounding citations payload
            citations_data = [c.model_dump() for c in resp.citations]
            citations_payload = json.dumps({"type": "citations", "citations": citations_data})
            yield f"data: {citations_payload}\n\n"
        except Exception as e:
            err_payload = json.dumps({"type": "error", "message": str(e)})
            yield f"data: {err_payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream"
        }
    )
