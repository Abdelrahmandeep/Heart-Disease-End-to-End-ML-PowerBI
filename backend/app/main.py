"""
Heart Disease Prediction API — Main Application
================================================
FastAPI entry point with lifespan management for ML model loading.
"""

import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db, close_db
from app.services.ml_service import ml_service
from app.routers import auth, predict, analytics, patients, health

# ── Logging ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


# ── Lifespan (Startup / Shutdown) ───────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan:
    - Startup: Load ML model, initialize DB
    - Shutdown: Close DB connections
    """
    logger.info("🚀 Starting Heart Disease Prediction API...")

    # Initialize database tables
    await init_db()
    logger.info("✅ Database initialized")

    # Load ML model
    try:
        # Robust path resolution
        app_dir = os.path.dirname(os.path.abspath(__file__))
        root_dir = os.path.dirname(os.path.dirname(app_dir))

        candidate_model_paths = [
            settings.MODEL_PATH,
            os.path.join(app_dir, "ml", "winning_model.pkl"),
            os.path.join(root_dir, "Machine Learning", "outputs", "verified", "artifacts", "primary", "winning_model.pkl"),
        ]
        
        resolved_model_path = next((p for p in candidate_model_paths if os.path.exists(p)), None)
        
        if resolved_model_path:
            ml_dir = os.path.dirname(resolved_model_path)
            scaler_path = os.path.join(ml_dir, "scaler.pkl")
            feature_names_path = os.path.join(ml_dir, "feature_names.pkl")
            ml_service.load_model(resolved_model_path, scaler_path, feature_names_path)
        else:
            logger.warning(
                f"⚠️  ML model not found in candidates: {candidate_model_paths}. "
                "Prediction endpoint will return 503."
            )
    except Exception as e:
        logger.error(f"❌ Failed to load ML model: {e}")

    logger.info("🫀 API is ready!")
    yield

    # Shutdown
    logger.info("🔌 Shutting down...")
    await close_db()
    logger.info("👋 Goodbye!")


# ── FastAPI App ─────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A comprehensive medical AI API for heart disease risk prediction, "
        "powered by LightGBM V2 with SHAP explainability. "
        "Built for the DEPI 2026 Graduation Project."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# ── CORS Middleware ─────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Register Routers ───────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(predict.router)
app.include_router(analytics.router)
app.include_router(patients.router)


# ── Root Endpoint ───────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    """API root — welcome message."""
    return {
        "message": "🫀 Heart Disease Prediction API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }
