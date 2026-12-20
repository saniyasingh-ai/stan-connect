"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal, init_db
from app.routes.auth import router as auth_router
from app.routes.collaboration_requests import router as collaboration_requests_router\nfrom app.routes.chat import router as chat_router
from app.routes.creators import router as creators_router
from app.seed import seed_creators


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables and seed demo creators once on server startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_creators(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name,
    description="API for discovering and connecting with nearby emerging creators.",
    version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-CSRF-Token"],
)

app.include_router(creators_router)
app.include_router(collaboration_requests_router)\napp.include_router(chat_router)
app.include_router(auth_router)


@app.get("/health", tags=["health"])
def health_check():
    """Simple check to confirm the backend server is running."""
    return {"status": "ok", "app": settings.app_name}
