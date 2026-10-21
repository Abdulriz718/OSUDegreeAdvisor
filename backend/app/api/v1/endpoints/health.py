from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


@router.get("", response_model=HealthResponse)
async def check_health() -> HealthResponse:
    """Return health check status for the backend service."""
    return HealthResponse(
        status="healthy",
        service="osu-degree-advisor-backend",
        version="0.1.0"
    )
