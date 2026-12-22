"""
Patients Router — Patient Data Access (Doctor/Admin only)
==========================================================
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.patient import (
    DimPatients,
    DimLifestyle,
    DimHealthStatus,
    DimConditions,
    FactDiagnosis,
)
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/patients", tags=["Patients"])


@router.get("/")
async def list_patients(
    search: str | None = None,
    age_group: str | None = None,
    risk_tier: str | None = None,
    segment: int | None = None,
    limit: int = Query(default=20, le=100),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    List patients with optional search and filters.
    Accessible to doctors and admins only.
    """
    if current_user.role not in ("doctor", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only doctors and admins can access patient data",
        )

    query = (
        select(
            DimPatients.patient_id,
            DimPatients.sex,
            DimPatients.age_numeric,
            DimPatients.age_group,
            DimPatients.race,
            FactDiagnosis.heart_disease,
            FactDiagnosis.risk_score,
            FactDiagnosis.risk_tier,
            FactDiagnosis.ml_probability,
            FactDiagnosis.ml_prediction,
            FactDiagnosis.patient_segment_label,
        )
        .join(FactDiagnosis, DimPatients.patient_id == FactDiagnosis.patient_id)
    )

    # Apply filters
    if search:
        query = query.where(
            or_(
                DimPatients.patient_id.ilike(f"%{search}%"),
                DimPatients.race.ilike(f"%{search}%"),
            )
        )
    if age_group:
        query = query.where(DimPatients.age_group == age_group)
    if risk_tier:
        query = query.where(FactDiagnosis.risk_tier == risk_tier)
    if segment is not None:
        query = query.where(FactDiagnosis.patient_segment == segment)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Apply pagination
    query = query.limit(limit).offset(offset)
    result = await db.execute(query)
    patients = result.all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "patients": [
            {
                "patient_id": p.patient_id,
                "sex": p.sex,
                "age": p.age_numeric,
                "age_group": p.age_group,
                "race": p.race,
                "heart_disease": p.heart_disease,
                "risk_score": round(float(p.risk_score or 0), 2),
                "risk_tier": p.risk_tier,
                "ml_probability": round(float(p.ml_probability or 0), 4),
                "ml_prediction": p.ml_prediction,
                "segment": p.patient_segment_label,
            }
            for p in patients
        ],
    }


@router.get("/{patient_id}")
async def get_patient(
    patient_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get full patient details including all dimensions."""
    if current_user.role not in ("doctor", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only doctors and admins can access patient data",
        )

    # Fetch patient demographics
    patient_result = await db.execute(
        select(DimPatients).where(DimPatients.patient_id == patient_id)
    )
    patient = patient_result.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    # Fetch all dimensions
    lifestyle_r = await db.execute(
        select(DimLifestyle).where(DimLifestyle.patient_id == patient_id)
    )
    health_r = await db.execute(
        select(DimHealthStatus).where(DimHealthStatus.patient_id == patient_id)
    )
    conditions_r = await db.execute(
        select(DimConditions).where(DimConditions.patient_id == patient_id)
    )
    fact_r = await db.execute(
        select(FactDiagnosis).where(FactDiagnosis.patient_id == patient_id)
    )

    lifestyle = lifestyle_r.scalar_one_or_none()
    health = health_r.scalar_one_or_none()
    conditions = conditions_r.scalar_one_or_none()
    fact = fact_r.scalar_one_or_none()

    return {
        "demographics": {
            "patient_id": patient.patient_id,
            "sex": patient.sex,
            "age_category": patient.age_category,
            "age_numeric": patient.age_numeric,
            "age_group": patient.age_group,
            "race": patient.race,
        },
        "lifestyle": {
            "smoking": lifestyle.smoking if lifestyle else None,
            "alcohol_drinking": lifestyle.alcohol_drinking if lifestyle else None,
            "physical_activity": lifestyle.physical_activity if lifestyle else None,
            "lifestyle_score": lifestyle.lifestyle_score if lifestyle else None,
            "lifestyle_category": lifestyle.lifestyle_category if lifestyle else None,
        } if lifestyle else None,
        "health_status": {
            "bmi": health.bmi if health else None,
            "bmi_category": health.bmi_category if health else None,
            "gen_health": health.gen_health if health else None,
            "health_score": health.health_score if health else None,
            "physical_health": health.physical_health if health else None,
            "mental_health": health.mental_health if health else None,
            "sleep_time": health.sleep_time if health else None,
            "sleep_quality": health.sleep_quality if health else None,
        } if health else None,
        "conditions": {
            "stroke": conditions.stroke if conditions else None,
            "diabetic": conditions.diabetic if conditions else None,
            "asthma": conditions.asthma if conditions else None,
            "kidney_disease": conditions.kidney_disease if conditions else None,
            "skin_cancer": conditions.skin_cancer if conditions else None,
            "comorbidity_count": conditions.comorbidity_count if conditions else None,
            "comorbidity_level": conditions.comorbidity_level if conditions else None,
        } if conditions else None,
        "diagnosis": {
            "heart_disease": fact.heart_disease if fact else None,
            "risk_score": round(float(fact.risk_score), 2) if fact and fact.risk_score else None,
            "risk_tier": fact.risk_tier if fact else None,
            "ml_probability": round(float(fact.ml_probability), 4) if fact and fact.ml_probability else None,
            "ml_prediction": fact.ml_prediction if fact else None,
            "patient_segment": fact.patient_segment if fact else None,
            "patient_segment_label": fact.patient_segment_label if fact else None,
        } if fact else None,
    }
