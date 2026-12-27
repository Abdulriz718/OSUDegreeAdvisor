from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.core.config import settings
from app.services import search
from app.services.ingest import ingest


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not search.get_courses():
        ingest()
    search.search("warm up the embedding model", "course", 1)
    yield


app = FastAPI(title="OSU Degree Advisor", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)
