"""
Analytics Router — Dashboard Data Endpoints
=============================================
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_db)):
    """Get overall dashboard KPIs."""
    return await analytics_service.get_overview_stats(db)


@router.get("/segments")
async def get_segments(db: AsyncSession = Depends(get_db)):
    """Get K-Means patient segment statistics."""
    return await analytics_service.get_segments(db)


@router.get("/risk-distribution")
async def get_risk_distribution(db: AsyncSession = Depends(get_db)):
    """Get patient distribution across risk tiers."""
    return await analytics_service.get_risk_distribution(db)


@router.get("/age-analysis")
async def get_age_analysis(db: AsyncSession = Depends(get_db)):
    """Get heart disease statistics by age group."""
    return await analytics_service.get_age_analysis(db)


@router.get("/geographic")
async def get_geographic(db: AsyncSession = Depends(get_db)):
    """Get per-state heart disease statistics."""
    return await analytics_service.get_geographic_data(db)


@router.get("/trends")
async def get_trends(db: AsyncSession = Depends(get_db)):
    """Get time-series trends (yearly)."""
    return await analytics_service.get_trends(db)


@router.get("/lifestyle-impact")
async def get_lifestyle_impact(db: AsyncSession = Depends(get_db)):
    """Get the impact of lifestyle habits on heart disease."""
    return await analytics_service.get_lifestyle_impact(db)


@router.get("/model-performance")
async def get_model_performance():
    """Return verified ML metrics dynamically from final_verified_metrics.json (no hardcoded numbers)."""
    from app.services.ml_service import ml_service

    primary = ml_service.final_metrics.get("primary")
    if primary:
        m = primary.get("metrics_calibrated_youden", {})
        cis = primary.get("bootstrap_95_cis_calibrated_youden", {})
        return {
            "status": "verified",
            "model_name": primary.get("winning_model_name", ml_service.model_name),
            "roc_auc": m.get("roc_auc"),
            "pr_auc": m.get("pr_auc"),
            "brier": m.get("brier"),
            "f1_score": m.get("f1"),
            "recall": m.get("recall"),
            "specificity": m.get("specificity"),
            "precision": m.get("precision"),
            "accuracy": m.get("accuracy"),
            "threshold": primary.get("threshold_youden", ml_service.threshold),
            "calibration_method": primary.get("calibration_method"),
            "n_features": primary.get("n_features"),
            "test_n": primary.get("test_n"),
            "bootstrap_95_cis": cis,
            "hyperparameters": primary.get("winning_hyperparameters", {}),
        }

    return {
        "status": "pending_final_test",
        "model_name": ml_service.model_name if ml_service.is_loaded else "not_loaded",
        "roc_auc": None,
        "pr_auc": None,
        "brier": None,
        "f1_score": None,
        "recall": None,
        "specificity": None,
        "precision": None,
        "accuracy": None,
        "threshold": ml_service.threshold if ml_service.is_loaded else None,
        "calibration_method": ml_service.winning_config.get("calibration", {}).get("best_calibration_method"),
        "n_features": len(ml_service.feature_names) if ml_service.is_loaded else None,
        "hyperparameters": ml_service.winning_config.get("winning_hyperparameters", {}),
    }


@router.get("/feature-importance")
async def get_feature_importance():
    """Return verified SHAP importances dynamically from feature_importance_final.csv."""
    from app.services.ml_service import ml_service

    return ml_service.feature_importance
