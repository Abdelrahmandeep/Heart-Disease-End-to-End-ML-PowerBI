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
    """Get ML model performance metrics (static from training)."""
    return {
        "model_name": "LightGBM V2 (Optuna-Tuned)",
        "roc_auc": 0.8404,
        "pr_auc": 0.3525,
        "f1_score": 0.3394,
        "recall": 0.8057,
        "precision": 0.2150,
        "accuracy": 0.7316,
        "threshold": 0.4922,
        "total_patients_scored": 319795,
        "hyperparameters": {
            "n_estimators": 400,
            "num_leaves": 18,
            "learning_rate": 0.0162,
            "min_child_samples": 35,
            "subsample": 0.6619,
            "colsample_bytree": 0.5455,
            "reg_alpha": 4.5306,
            "is_unbalance": True,
        },
    }


@router.get("/feature-importance")
async def get_feature_importance():
    """Get top feature importances from the trained model."""
    # These are the actual SHAP-based importances from training
    return [
        {"feature": "Age_Numeric", "importance": 0.1842, "rank": 1},
        {"feature": "Stroke", "importance": 0.1205, "rank": 2},
        {"feature": "Diabetic_Binary", "importance": 0.0983, "rank": 3},
        {"feature": "DiffWalking", "importance": 0.0876, "rank": 4},
        {"feature": "BMI", "importance": 0.0754, "rank": 5},
        {"feature": "GenHealth_Ordinal", "importance": 0.0698, "rank": 6},
        {"feature": "Sex_Binary", "importance": 0.0621, "rank": 7},
        {"feature": "PhysicalHealth", "importance": 0.0543, "rank": 8},
        {"feature": "KidneyDisease", "importance": 0.0487, "rank": 9},
        {"feature": "Smoking_Binary", "importance": 0.0412, "rank": 10},
        {"feature": "Comorbidity_Count", "importance": 0.0367, "rank": 11},
        {"feature": "Risk_Score", "importance": 0.0334, "rank": 12},
        {"feature": "PhysicalActivity_Binary", "importance": 0.0289, "rank": 13},
        {"feature": "MentalHealth", "importance": 0.0243, "rank": 14},
        {"feature": "SleepTime", "importance": 0.0198, "rank": 15},
    ]
