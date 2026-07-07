# src/main.py
import logging
from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from starlette.staticfiles import StaticFiles

from .config import get_settings
from .database import create_db_and_tables, SessionLocal
from .core.embeddings import load_embedding_model, is_model_loaded, unload_model
from .services.matching_service import MatchingService
from .routers import auth_router, profile_router, mentorship_router, frontend_router, matching_router, feedback_router

# Configure logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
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
    """Initialize application on startup with lazy loading"""
    logger.info("Application startup event triggered.")
    try:
        # Create database tables (doesn't require embedding model)
        create_db_and_tables()
        
        # Initialize FAISS index with mentors (doesn't require embedding model)
        with SessionLocal() as db:
            matching_service = MatchingService(db)
            matching_service.initialize_faiss_with_mentors()
        
        # Start embedding model loading in background (non-blocking)
        # This allows the app to start immediately while the model loads
        import threading
        from .core.embeddings import load_embedding_model
        
        def load_model_background():
            try:
                logger.info("Starting background embedding model load...")
                load_embedding_model()
                logger.info("Background embedding model load complete.")
            except Exception as e:
                logger.error(f"Background model load failed: {e}")
        
        background_thread = threading.Thread(target=load_model_background, daemon=True)
        background_thread.start()
        
        logger.info("Startup sequence completed successfully. Model loading in background.")
        
        # Log memory usage
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            logger.info(f"Memory usage after startup: {memory_mb:.2f} MB")
        except ImportError:
            pass
            
    except Exception as e:
        logger.critical(f"Critical error during startup: {e}", exc_info=True)

@app.get("/health")
async def health_check():
    """Health check endpoint with model loading status"""
    try:
        # Check FAISS index status
        from .core.vector_store import faiss_index_manager
        faiss_stats = faiss_index_manager.get_stats()
        
        # Check embedding model status
        model_loaded = is_model_loaded()
        
        return {
            "status": "healthy" if model_loaded else "warming_up",
            "faiss": faiss_stats,
            "embedding_model": settings.EMBEDDING_MODEL_NAME,
            "model_loaded": model_loaded,
            "message": "Model loading in background" if not model_loaded else "Model ready"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}

@app.get("/warmup")
async def warmup_model():
    """
    Warm up the embedding model explicitly.
    Call this endpoint to ensure the model is loaded before making requests.
    """
    try:
        if is_model_loaded():
            return {"status": "already_warmed", "message": "Model is already loaded"}
        
        # Force load the model
        load_embedding_model()
        return {"status": "warming", "message": "Model loading started"}
    except Exception as e:
        logger.error(f"Warmup failed: {e}")
        return {"status": "error", "error": str(e)}

# Optional: Add cleanup on shutdown
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    try:
        from .core.embeddings import unload_model
        unload_model()
        logger.info("Embedding model unloaded on shutdown")
    except Exception as e:
        logger.error(f"Error during shutdown cleanup: {e}")

# Optional: Middleware to ensure model is loaded before embedding operations
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import time

class ModelWarmupMiddleware(BaseHTTPMiddleware):
    """Warm up model before embedding-related requests if not already loaded"""
    
    async def dispatch(self, request: Request, call_next):
        # Check if this is an embedding-related endpoint
        path = request.url.path
        embedding_paths = ['/match', '/mentors', '/recommendations', '/embed']
        
        if any(path.startswith(p) for p in embedding_paths):
            # Check if model is loaded, if not, start loading
            if not is_model_loaded():
                logger.info(f"Model not loaded for {path}, starting load...")
                # Start loading but don't block (lazy loading will handle it)
                import threading
                from .core.embeddings import load_embedding_model
                threading.Thread(target=load_embedding_model, daemon=True).start()
        
        return await call_next(request)

# Uncomment to enable middleware (optional)
# app.add_middleware(ModelWarmupMiddleware)