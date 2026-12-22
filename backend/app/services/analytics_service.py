"""
Analytics Service — Data Aggregation & Statistics
==================================================
Provides dashboard-ready statistics from the Star Schema.
"""

from sqlalchemy import select, func, case, cast, Float
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.patient import (
    DimPatients,
    DimLifestyle,
    DimHealthStatus,
    DimConditions,
    DimGeography,
    DimDate,
    FactDiagnosis,
)


async def get_overview_stats(db: AsyncSession) -> dict:
    """Get overall KPIs for the dashboard."""
    result = await db.execute(
        select(
            func.count(FactDiagnosis.patient_id).label("total"),
            func.sum(FactDiagnosis.heart_disease).label("hd_count"),
            func.avg(FactDiagnosis.risk_score).label("avg_risk"),
            func.avg(FactDiagnosis.ml_probability).label("avg_prob"),
        )
    )
    row = result.one()

    # Average age from dim_patients
    age_result = await db.execute(
        select(func.avg(DimPatients.age_numeric))
    )
    avg_age = age_result.scalar() or 0

    # Average BMI from dim_health_status
    bmi_result = await db.execute(
        select(func.avg(DimHealthStatus.bmi))
    )
    avg_bmi = bmi_result.scalar() or 0

    total = row.total or 0
    hd_count = int(row.hd_count or 0)

    return {
        "total_patients": total,
        "heart_disease_count": hd_count,
        "heart_disease_percentage": round(hd_count / total * 100, 2) if total > 0 else 0,
        "average_risk_score": round(float(row.avg_risk or 0), 2),
        "average_ml_probability": round(float(row.avg_prob or 0), 4),
        "average_age": round(float(avg_age), 1),
        "average_bmi": round(float(avg_bmi), 1),
    }


async def get_segments(db: AsyncSession) -> list[dict]:
    """Get K-Means patient segment statistics."""
    result = await db.execute(
        select(
            FactDiagnosis.patient_segment,
            FactDiagnosis.patient_segment_label,
            func.count(FactDiagnosis.patient_id).label("count"),
            func.avg(FactDiagnosis.risk_score).label("avg_risk"),
            func.avg(FactDiagnosis.ml_probability).label("avg_prob"),
        )
        .where(FactDiagnosis.patient_segment.isnot(None))
        .group_by(FactDiagnosis.patient_segment, FactDiagnosis.patient_segment_label)
        .order_by(FactDiagnosis.patient_segment)
    )
    rows = result.all()

    total = sum(r.count for r in rows)
    segments = []
    for r in rows:
        segments.append({
            "segment_id": r.patient_segment,
            "segment_label": r.patient_segment_label or f"Segment {r.patient_segment}",
            "patient_count": r.count,
            "percentage": round(r.count / total * 100, 1) if total > 0 else 0,
            "avg_risk_score": round(float(r.avg_risk or 0), 2),
            "avg_ml_probability": round(float(r.avg_prob or 0), 4),
        })
    return segments


async def get_risk_distribution(db: AsyncSession) -> list[dict]:
    """Get patient distribution across risk tiers."""
    result = await db.execute(
        select(
            FactDiagnosis.risk_tier,
            func.count(FactDiagnosis.patient_id).label("count"),
        )
        .where(FactDiagnosis.risk_tier.isnot(None))
        .group_by(FactDiagnosis.risk_tier)
    )
    rows = result.all()
    total = sum(r.count for r in rows)

    return [
        {
            "risk_tier": r.risk_tier,
            "count": r.count,
            "percentage": round(r.count / total * 100, 1) if total > 0 else 0,
        }
        for r in rows
    ]


async def get_age_analysis(db: AsyncSession) -> list[dict]:
    """Get heart disease statistics by age group."""
    result = await db.execute(
        select(
            DimPatients.age_group,
            func.count(DimPatients.patient_id).label("total"),
            func.sum(FactDiagnosis.heart_disease).label("hd_count"),
            func.avg(FactDiagnosis.risk_score).label("avg_risk"),
            func.avg(FactDiagnosis.ml_probability).label("avg_prob"),
        )
        .join(FactDiagnosis, DimPatients.patient_id == FactDiagnosis.patient_id)
        .where(DimPatients.age_group.isnot(None))
        .group_by(DimPatients.age_group)
    )
    rows = result.all()

    return [
        {
            "age_group": r.age_group,
            "total_count": r.total,
            "hd_count": int(r.hd_count or 0),
            "hd_percentage": round(int(r.hd_count or 0) / r.total * 100, 1)
            if r.total > 0 else 0,
            "avg_risk_score": round(float(r.avg_risk or 0), 2),
            "avg_ml_probability": round(float(r.avg_prob or 0), 4),
        }
        for r in rows
    ]


async def get_geographic_data(db: AsyncSession) -> list[dict]:
    """Get per-state heart disease statistics."""
    result = await db.execute(
        select(
            FactDiagnosis.state,
            DimGeography.state_name,
            DimGeography.region,
            DimGeography.hd_prevalence,
            func.count(FactDiagnosis.patient_id).label("count"),
            func.sum(FactDiagnosis.heart_disease).label("hd_count"),
            func.avg(FactDiagnosis.risk_score).label("avg_risk"),
        )
        .outerjoin(DimGeography, FactDiagnosis.state == DimGeography.state)
        .where(FactDiagnosis.state.isnot(None))
        .group_by(
            FactDiagnosis.state,
            DimGeography.state_name,
            DimGeography.region,
            DimGeography.hd_prevalence,
        )
    )
    rows = result.all()

    return [
        {
            "state": r.state,
            "state_name": r.state_name,
            "region": r.region,
            "patient_count": r.count,
            "hd_count": int(r.hd_count or 0),
            "hd_percentage": round(int(r.hd_count or 0) / r.count * 100, 1)
            if r.count > 0 else 0,
            "avg_risk_score": round(float(r.avg_risk or 0), 2),
            "hd_prevalence": float(r.hd_prevalence) if r.hd_prevalence else None,
        }
        for r in rows
    ]


async def get_trends(db: AsyncSession) -> list[dict]:
    """Get time-series trends (yearly)."""
    result = await db.execute(
        select(
            DimDate.year,
            func.count(FactDiagnosis.patient_id).label("count"),
            func.sum(FactDiagnosis.heart_disease).label("hd_count"),
            func.avg(FactDiagnosis.risk_score).label("avg_risk"),
        )
        .join(DimDate, FactDiagnosis.date_id == DimDate.date_id)
        .where(DimDate.year.isnot(None))
        .group_by(DimDate.year)
        .order_by(DimDate.year)
    )
    rows = result.all()

    return [
        {
            "year": r.year,
            "patient_count": r.count,
            "hd_count": int(r.hd_count or 0),
            "hd_percentage": round(int(r.hd_count or 0) / r.count * 100, 1)
            if r.count > 0 else 0,
            "avg_risk_score": round(float(r.avg_risk or 0), 2),
        }
        for r in rows
    ]
