"""
Health Check Router
===================
"""

from fastapi import APIRouter
from app.services.ml_service import ml_service
from app.config import get_settings

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/health")
async def health_check():
    """Check the health of the API and its components."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "model_loaded": ml_service.is_loaded,
        "model_version": ml_service.model_name if ml_service.is_loaded else "not loaded",
    }
