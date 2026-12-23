"""
Predict Router — ML Model Predictions with SHAP Explanations
=============================================================
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.prediction import PredictionInput, PredictionResult, PredictionHistoryResponse
from app.services.ml_service import ml_service
from app.models.prediction import PredictionHistory
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/predict", tags=["Predictions"])


@router.post("/", response_model=PredictionResult)
async def predict(
    patient: PredictionInput,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Predict heart disease risk for a patient.
    Returns probability, diagnosis, risk score, SHAP explanations, and patient segment.
    """
    if not ml_service.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML model is not loaded. Please try again later.",
        )

    # Convert Pydantic model to dict for ML service
    patient_data = patient.model_dump()

    try:
        result = ml_service.predict(patient_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}",
        )

    # Save prediction to history
    prediction_record = PredictionHistory(
        user_id=current_user.id,
        input_data=patient_data,
        probability=result["probability"],
        prediction=result["prediction"],
        risk_score=result["risk_score"],
        risk_tier=result["risk_tier"],
        patient_segment=result["patient_segment"],
        patient_segment_label=result["patient_segment_label"],
        shap_values={f["feature"]: f["contribution"] for f in result["shap_values"]},
        model_version=result["model_version"],
    )
    db.add(prediction_record)
    await db.flush()
    await db.refresh(prediction_record)

    result["prediction_id"] = prediction_record.id
    return result


@router.get("/history", response_model=list[PredictionHistoryResponse])
async def get_prediction_history(
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get the current user's prediction history."""
    query = (
        select(PredictionHistory)
        .where(PredictionHistory.user_id == current_user.id)
        .order_by(desc(PredictionHistory.created_at))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{prediction_id}", response_model=PredictionResult)
async def get_prediction_detail(
    prediction_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get detailed prediction result including SHAP values."""
    query = select(PredictionHistory).where(
        PredictionHistory.id == prediction_id,
        PredictionHistory.user_id == current_user.id,
    )
    result = await db.execute(query)
    prediction = result.scalar_one_or_none()

    if prediction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prediction not found",
        )

    # Reconstruct SHAP values from stored JSON
    shap_list = [
        {"feature": k, "value": 0, "contribution": v}
        for k, v in (prediction.shap_values or {}).items()
    ]
    shap_list.sort(key=lambda x: abs(x["contribution"]), reverse=True)

    return {
        "probability": prediction.probability,
        "prediction": prediction.prediction,
        "diagnosis": "POSITIVE" if prediction.prediction == 1 else "NEGATIVE",
        "threshold_used": round(ml_service.threshold, 4),
        "risk_score": prediction.risk_score or 0,
        "risk_tier": prediction.risk_tier or "Unknown",
        "patient_segment": prediction.patient_segment or 0,
        "patient_segment_label": prediction.patient_segment_label or "Unknown",
        "shap_values": shap_list,
        "base_value": 0,
        "model_version": prediction.model_version,
        "prediction_id": prediction.id,
    }
