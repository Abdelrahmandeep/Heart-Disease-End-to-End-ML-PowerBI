"""
Analytics Schemas — Response models for dashboard and analytics endpoints.
"""

from pydantic import BaseModel, Field


class OverviewStats(BaseModel):
    """KPI overview for the dashboard."""
    total_patients: int
    heart_disease_count: int
    heart_disease_percentage: float
    average_risk_score: float
    average_ml_probability: float
    average_age: float
    average_bmi: float
    highest_risk_state: str | None = None


class SegmentData(BaseModel):
    """K-Means patient segment statistics."""
    segment_id: int
    segment_label: str
    patient_count: int
    percentage: float
    avg_age: float
    avg_bmi: float
    avg_comorbidity_count: float
    avg_risk_score: float
    avg_ml_probability: float


class RiskDistribution(BaseModel):
    """Distribution of patients across risk tiers."""
    risk_tier: str
    count: int
    percentage: float


class AgeAnalysis(BaseModel):
    """Heart disease statistics per age group."""
    age_group: str
    total_count: int
    hd_count: int
    hd_percentage: float
    avg_risk_score: float
    avg_ml_probability: float


class GeographicData(BaseModel):
    """Per-state heart disease statistics."""
    state: str
    state_name: str | None = None
    region: str | None = None
    patient_count: int
    hd_count: int
    hd_percentage: float
    avg_risk_score: float
    hd_prevalence: float | None = None


class LifestyleImpact(BaseModel):
    """Impact of lifestyle factors on heart disease."""
    factor: str
    value: str
    total_count: int
    hd_count: int
    hd_percentage: float


class FeatureImportance(BaseModel):
    """Model feature importance."""
    feature: str
    importance: float
    rank: int


class ModelPerformance(BaseModel):
    """ML model performance metrics."""
    model_name: str = "LightGBM V2"
    roc_auc: float = 0.8404
    pr_auc: float = 0.3525
    f1_score: float = 0.3394
    recall: float = 0.8057
    precision: float = 0.2150
    accuracy: float = 0.7316
    threshold: float = 0.4922
    total_patients_scored: int = 319795


class TrendData(BaseModel):
    """Time-series trend data point."""
    year: int
    quarter: int | None = None
    month: int | None = None
    patient_count: int
    hd_count: int
    hd_percentage: float
    avg_risk_score: float
