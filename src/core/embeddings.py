# src/embedding.py
from sentence_transformers import SentenceTransformer
import numpy as np
import logging
import gc
import threading
from typing import List, Optional, Union
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Export the embedding dimension constant
EMBEDDING_DIM = settings.EMBEDDING_DIMENSION

# Model instance with thread-safe lazy loading
_model = None
_model_lock = threading.Lock()
_model_loaded = False

def load_embedding_model():
    """
    Lazy load the embedding model with thread safety.
    Model is only loaded when first needed.
    """
    global _model, _model_loaded
    
    # Quick check without lock for performance
    if _model_loaded and _model is not None:
        return _model
    
    # Thread-safe loading
    with _model_lock:
        # Double-check after acquiring lock
        if _model_loaded and _model is not None:
            return _model
        
        try:
            # Force garbage collection before loading
            gc.collect()
            
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL_NAME}")
            
            # Load with memory optimizations
            _model = SentenceTransformer(
                settings.EMBEDDING_MODEL_NAME,
                device='cpu'  # Force CPU to avoid GPU memory issues
            )
            
            # Use half precision to reduce memory usage (optional)
            # _model.half()
            
            _model_loaded = True
            logger.info(f"Model {settings.EMBEDDING_MODEL_NAME} loaded successfully")
            
            # Log memory usage if available
            try:
                import psutil
                process = psutil.Process()
                memory_mb = process.memory_info().rss / 1024 / 1024
                logger.info(f"Current memory usage: {memory_mb:.2f} MB")
            except ImportError:
                pass
                
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            _model = None
            _model_loaded = False
            raise RuntimeError(f"Could not load embedding model: {e}")
    
    return _model

def get_embeddings(texts: Union[str, List[str]]) -> Optional[List[List[float]]]:
    """
    Generate embeddings for input text(s) with lazy loading.
    
    Args:
        texts: Single string or list of strings
    
    Returns:
        List of embeddings as lists of floats, or None if error
    """
    # Convert single string to list
    if isinstance(texts, str):
        texts = [texts]
    
    # Validate input
    if not texts or not all(isinstance(text, str) for text in texts):
        logger.warning("Invalid input: texts must be non-empty strings")
        return None
    
    # Trim long texts to save memory and avoid token limits
    max_length = 512  # Limit to prevent memory issues
    trimmed_texts = [text[:max_length] if len(text) > max_length else text for text in texts]
    
    if trimmed_texts != texts:
        logger.info(f"Trimmed {len(texts) - len(trimmed_texts)} long texts to {max_length} characters")
    
    try:
        # Lazy load the model
        model = load_embedding_model()
        
        # Generate embeddings with memory optimizations
        embeddings = model.encode(
            trimmed_texts,
            convert_to_numpy=True,
            show_progress_bar=False,
            batch_size=32,  # Process in batches to save memory
            normalize_embeddings=True  # For consistent similarity comparisons
        )
        
        # Validate embeddings
        if np.isnan(embeddings).any():
            logger.error("Generated embeddings contain NaN values")
            return None
        
        # Convert to list and return
        return embeddings.tolist()
        
    except MemoryError as e:
        logger.error(f"Memory error during embedding generation: {e}")
        # Try to free memory
        gc.collect()
        return None
    except Exception as e:
        logger.error(f"Error during embedding generation: {e}")
        return None

def get_single_embedding(text: str) -> Optional[List[float]]:
    """
    Convenience function to get embedding for a single text.
    """
    result = get_embeddings(text)
    return result[0] if result else None

def get_embedding_batch(texts: List[str], batch_size: int = 16) -> Optional[List[List[float]]]:
    """
    Get embeddings for a batch of texts with explicit batch control.
    Useful for large batches to prevent memory issues.
    """
    if not texts:
        return None
    
    all_embeddings = []
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        embeddings = get_embeddings(batch)
        if embeddings is None:
            return None
        all_embeddings.extend(embeddings)
        
        # Free memory after each batch
        if len(texts) > batch_size:
            gc.collect()
    
    return all_embeddings

def unload_model():
    """
    Explicitly unload the model to free memory.
    Call this after batch processing large datasets.
    """
    global _model, _model_loaded
    
    with _model_lock:
        if _model is not None:
            logger.info("Unloading embedding model to free memory")
            del _model
            _model = None
            _model_loaded = False
            gc.collect()
            logger.info("Model unloaded successfully")

def is_model_loaded() -> bool:
    """Check if the model is currently loaded."""
    return _model_loaded and _model is not None

# Optional: Auto-unload after inactivity
class AutoUnloadEmbedding:
    """
    Context manager for auto-unloading embeddings after use.
    
    Usage:
        with AutoUnloadEmbedding():
            embeddings = get_embeddings(texts)
            # Model will be unloaded after this block
    """
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        unload_model()

# Example usage with context manager
# with AutoUnloadEmbedding():
#     embeddings = get_embeddings("Your text here")