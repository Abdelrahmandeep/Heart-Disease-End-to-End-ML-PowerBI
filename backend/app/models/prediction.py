"""
Prediction History Model
========================
Stores every prediction made through the API for audit and history.
"""

from datetime import datetime
from sqlalchemy import Integer, Float, String, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class PredictionHistory(Base):
    """
    Records each prediction request:
    - input_data: the raw patient data submitted (JSONB)
    - probability: ML model output probability
    - prediction: final binary prediction (0/1) after Youden threshold
    - risk_score: composite risk score (0-10)
    - risk_tier: Low/Medium/High/Critical
    - patient_segment: K-Means cluster (0-4)
    - shap_values: SHAP explanation as JSON { feature: value }
    """
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    input_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    probability: Mapped[float] = mapped_column(Float, nullable=False)
    prediction: Mapped[int] = mapped_column(Integer, nullable=False)  # 0 or 1
    risk_score: Mapped[float] = mapped_column(Float, nullable=True)
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=True)
    patient_segment: Mapped[int] = mapped_column(Integer, nullable=True)
    patient_segment_label: Mapped[str] = mapped_column(String(50), nullable=True)
    shap_values: Mapped[dict] = mapped_column(JSONB, nullable=True)
    model_version: Mapped[str] = mapped_column(String(20), default="v2")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    # Relationships
    user = relationship("User", back_populates="predictions")

    def __repr__(self) -> str:
        return (
            f"<Prediction(id={self.id}, probability={self.probability:.2f}, "
            f"prediction={self.prediction})>"
        )
