"""FastAPI application entry point (Milestone 1 skeleton)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes.creators import router as creators_router

app = FastAPI(
    title=settings.app_name,
    description="API for discovering and connecting with nearby emerging creators.",
    version="0.1.0",
)

# Allow the Vite React frontend to communicate with this backend locally.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(creators_router)


@app.get("/health", tags=["health"])
def health_check():
    """Simple check to confirm the backend server is running."""
    return {"status": "ok", "app": settings.app_name}
