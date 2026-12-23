"""
Prediction Schemas — Request/Response models for ML predictions.
"""

from datetime import datetime
from pydantic import BaseModel, Field


class PredictionInput(BaseModel):
    """
    Patient data for heart disease prediction.
    Matches the feature set used by the LightGBM V2 model.
    """
    # Demographics
    age_category: str = Field(
        ..., description="Age range, e.g. '55-59'",
        examples=["55-59"]
    )
    sex: str = Field(..., description="Male or Female", examples=["Male"])
    race: str = Field(
        ..., description="Patient race/ethnicity",
        examples=["White"]
    )

    # Health Metrics
    bmi: float = Field(..., ge=10.0, le=100.0, description="Body Mass Index", examples=[28.5])
    gen_health: str = Field(
        ..., description="General health self-assessment",
        examples=["Good"]
    )
    physical_health: float = Field(
        ..., ge=0, le=30,
        description="Days of poor physical health (past 30 days)",
        examples=[5.0]
    )
    mental_health: float = Field(
        ..., ge=0, le=30,
        description="Days of poor mental health (past 30 days)",
        examples=[3.0]
    )
    sleep_time: float = Field(
        ..., ge=1, le=24,
        description="Average hours of sleep per night",
        examples=[7.0]
    )
    diff_walking: str = Field(
        ..., description="Difficulty walking or climbing stairs (Yes/No)",
        examples=["No"]
    )

    # Conditions
    stroke: str = Field(..., description="Ever had a stroke (Yes/No)", examples=["No"])
    diabetic: str = Field(
        ..., description="Diabetes status",
        examples=["No"]
    )
    asthma: str = Field(..., description="Has asthma (Yes/No)", examples=["No"])
    kidney_disease: str = Field(
        ..., description="Has kidney disease (Yes/No)", examples=["No"]
    )
    skin_cancer: str = Field(
        ..., description="Has skin cancer (Yes/No)", examples=["No"]
    )

    # Lifestyle
    smoking: str = Field(..., description="Smoked ≥100 cigarettes (Yes/No)", examples=["No"])
    alcohol_drinking: str = Field(
        ..., description="Heavy drinker (Yes/No)", examples=["No"]
    )
    physical_activity: str = Field(
        ..., description="Physical activity in past 30 days (Yes/No)",
        examples=["Yes"]
    )


class ShapFeature(BaseModel):
    """Single SHAP feature contribution."""
    feature: str
    value: float
    contribution: float


class PredictionResult(BaseModel):
    """Full prediction response including SHAP explanations."""
    # Core prediction
    probability: float = Field(
        ..., description="ML model probability (0.0 - 1.0)"
    )
    prediction: int = Field(
        ..., description="Binary prediction (0=Negative, 1=Positive)"
    )
    diagnosis: str = Field(
        ..., description="POSITIVE or NEGATIVE"
    )
    threshold_used: float = Field(
        default=0.5, description="Validation-selected Youden's J threshold from winning_config.json"
    )

    # Risk assessment
    risk_score: float = Field(
        ..., description="Composite risk score (0-10)"
    )
    risk_tier: str = Field(
        ..., description="Low / Medium / High / Critical"
    )

    # Patient segment
    patient_segment: int = Field(
        ..., description="K-Means cluster number (0-4)"
    )
    patient_segment_label: str = Field(
        ..., description="Cluster label name"
    )

    # SHAP explanations
    shap_values: list[ShapFeature] = Field(
        ..., description="SHAP feature contributions sorted by importance"
    )
    base_value: float = Field(
        ..., description="SHAP base value (expected value)"
    )

    # Metadata
    model_version: str = "v2"
    prediction_id: int | None = None


class PredictionHistoryResponse(BaseModel):
    """Prediction history list item."""
    id: int
    probability: float
    prediction: int
    risk_score: float | None
    risk_tier: str | None
    patient_segment_label: str | None
    model_version: str
    created_at: datetime

    model_config = {"from_attributes": True}
