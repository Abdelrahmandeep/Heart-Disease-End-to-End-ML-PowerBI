"""
Patient Data Models — Star Schema (PostgreSQL)
===============================================
ORM models mirroring the existing SQL Server Star Schema:
- 6 Dimension tables
- 1 Fact table (fact_diagnosis)
"""

from sqlalchemy import String, Float, Integer, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


# ═══════════════════════════════════════════════════════════════════════
# Dimension Tables
# ═══════════════════════════════════════════════════════════════════════


class DimPatients(Base):
    """Demographics dimension — patient identity and demographics."""
    __tablename__ = "dim_patients"

    patient_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    sex: Mapped[str] = mapped_column(String(10), nullable=True)
    age_category: Mapped[str] = mapped_column(String(20), nullable=True)
    age_numeric: Mapped[float] = mapped_column(Float, nullable=True)
    age_group: Mapped[str] = mapped_column(String(20), nullable=True)
    race: Mapped[str] = mapped_column(String(50), nullable=True)


class DimLifestyle(Base):
    """Lifestyle dimension — smoking, alcohol, physical activity."""
    __tablename__ = "dim_lifestyle"

    patient_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    smoking: Mapped[str] = mapped_column(String(5), nullable=True)
    alcohol_drinking: Mapped[str] = mapped_column(String(5), nullable=True)
    physical_activity: Mapped[str] = mapped_column(String(5), nullable=True)
    lifestyle_score: Mapped[float] = mapped_column(Float, nullable=True)
    lifestyle_category: Mapped[str] = mapped_column(String(20), nullable=True)


class DimHealthStatus(Base):
    """Health status dimension — BMI, general health, sleep, mental/physical health."""
    __tablename__ = "dim_health_status"

    patient_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    bmi: Mapped[float] = mapped_column(Float, nullable=True)
    bmi_category: Mapped[str] = mapped_column(String(30), nullable=True)
    bmi_risk: Mapped[str] = mapped_column(String(20), nullable=True)
    gen_health: Mapped[str] = mapped_column(String(20), nullable=True)
    health_score: Mapped[float] = mapped_column(Float, nullable=True)
    physical_health: Mapped[float] = mapped_column(Float, nullable=True)
    mental_health: Mapped[float] = mapped_column(Float, nullable=True)
    sleep_time: Mapped[float] = mapped_column(Float, nullable=True)
    sleep_quality: Mapped[str] = mapped_column(String(20), nullable=True)
    diff_walking: Mapped[str] = mapped_column(String(5), nullable=True)


class DimConditions(Base):
    """Comorbid conditions dimension — chronic diseases."""
    __tablename__ = "dim_conditions"

    patient_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    stroke: Mapped[str] = mapped_column(String(5), nullable=True)
    diabetic: Mapped[str] = mapped_column(String(30), nullable=True)
    diabetic_binary: Mapped[str] = mapped_column(String(5), nullable=True)
    asthma: Mapped[str] = mapped_column(String(5), nullable=True)
    kidney_disease: Mapped[str] = mapped_column(String(5), nullable=True)
    skin_cancer: Mapped[str] = mapped_column(String(5), nullable=True)
    comorbidity_count: Mapped[int] = mapped_column(Integer, nullable=True)
    comorbidity_level: Mapped[str] = mapped_column(String(20), nullable=True)


class DimGeography(Base):
    """Geography dimension — US states with health statistics."""
    __tablename__ = "dim_geography"

    state: Mapped[str] = mapped_column(String(5), primary_key=True)
    state_name: Mapped[str] = mapped_column(String(50), nullable=True)
    region: Mapped[str] = mapped_column(String(20), nullable=True)
    population_millions: Mapped[float] = mapped_column(Float, nullable=True)
    hd_prevalence: Mapped[float] = mapped_column(Float, nullable=True)
    obesity_rate: Mapped[float] = mapped_column(Float, nullable=True)
    smoking_rate: Mapped[float] = mapped_column(Float, nullable=True)
    poverty_rate: Mapped[float] = mapped_column(Float, nullable=True)
    health_rank: Mapped[int] = mapped_column(Integer, nullable=True)


class DimDate(Base):
    """Date dimension — temporal analysis (simulated for CDC 2020 data)."""
    __tablename__ = "dim_date"

    date_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    year: Mapped[int] = mapped_column(Integer, nullable=True)
    quarter: Mapped[int] = mapped_column(Integer, nullable=True)
    month: Mapped[int] = mapped_column(Integer, nullable=True)
    season: Mapped[str] = mapped_column(String(10), nullable=True)


# ═══════════════════════════════════════════════════════════════════════
# Fact Table
# ═══════════════════════════════════════════════════════════════════════


class FactDiagnosis(Base):
    """
    Central fact table — links to all dimensions.
    Contains the actual diagnosis, ML predictions, risk scores, and patient segments.
    """
    __tablename__ = "fact_diagnosis"

    patient_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("dim_patients.patient_id"), primary_key=True
    )
    heart_disease: Mapped[int] = mapped_column(Integer, nullable=True)  # 0 or 1
    risk_score: Mapped[float] = mapped_column(Float, nullable=True)  # 0-10
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=True)  # Low/Medium/High/Critical
    ml_probability: Mapped[float] = mapped_column(Float, nullable=True)  # 0.0 - 1.0
    ml_prediction: Mapped[int] = mapped_column(Integer, nullable=True)  # 0 or 1
    patient_segment: Mapped[int] = mapped_column(Integer, nullable=True)  # 0-4
    patient_segment_label: Mapped[str] = mapped_column(String(50), nullable=True)
    state: Mapped[str] = mapped_column(
        String(5), ForeignKey("dim_geography.state"), nullable=True
    )
    date_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("dim_date.date_id"), nullable=True
    )
