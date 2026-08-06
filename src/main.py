# src/main.py
import logging
from fastapi import FastAPI
from starlette.staticfiles import StaticFiles

from .config import get_settings
from .database import create_db_and_tables
from .routers import auth_router, profile_router, mentorship_router, frontend_router, matching_router, feedback_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title="Career-Focused Mentorship Matching API",
    description="A lightweight neural-matching pipeline for mentor-mentee recommendations.",
    version="1.0.0",
)

# Static files and templates
app.mount("/static", StaticFiles(directory="src/static"), name="static")

# Include routers
app.include_router(auth_router.router)
app.include_router(profile_router.router)
app.include_router(mentorship_router.router)
app.include_router(matching_router.router)
app.include_router(frontend_router.router)
app.include_router(feedback_router.router)

@app.on_event("startup")
async def startup_event():
    """Minimal startup - no heavy operations"""
    logger.info("🚀 Application starting...")
    try:
        # Only create database tables (low memory)
        create_db_and_tables()
        logger.info("✅ Database tables ready")
        logger.info("✅ Application started successfully")
    except Exception as e:
        logger.error(f"❌ Startup error: {e}")
        raise

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "mentorship-match"}

@app.get("/")
async def root():
    return {"message": "Mentorship Matching API", "status": "running"}  # ← Fixed!