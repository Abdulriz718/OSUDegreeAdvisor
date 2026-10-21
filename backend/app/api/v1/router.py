from fastapi import APIRouter
from app.api.v1.endpoints import chat, courses, health

api_router = APIRouter()

# Include endpoint subrouters with designated prefixes and tags
api_router.include_router(
    health.router,
    prefix="/health",
    tags=["Health"]
)

api_router.include_router(
    chat.router,
    prefix="/chat",
    tags=["Chat & Degree Advisory"]
)

api_router.include_router(
    courses.router,
    prefix="/courses",
    tags=["Courses & Catalog"]
)
