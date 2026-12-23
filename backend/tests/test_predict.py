"""
Tests for ML Prediction Logic, Shared features.py Parity, and Verified Artifacts.
"""
import os
import sys
from pathlib import Path

import pytest

# Ensure root features.py is importable
_APP_ROOT = Path(__file__).resolve().parents[1]
for _cand in ("/app/shared", str(_APP_ROOT.parent)):
    if _cand not in sys.path and os.path.exists(os.path.join(_cand, "features.py")):
        sys.path.insert(0, _cand)

import features as feat  # noqa: E402
from app.services.ml_service import ml_service  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def setup_ml_model():
    """Load verified ML bundle if present (synced after RUN_FINAL_TEST=True)."""
    ml_dir = _APP_ROOT / "app" / "ml"
    model_path = ml_dir / "winning_model.pkl"
    scaler_path = ml_dir / "scaler.pkl"
    feature_names_path = ml_dir / "feature_names.pkl"

    if model_path.exists() and scaler_path.exists() and feature_names_path.exists():
        ml_service.load_model(str(model_path), str(scaler_path), str(feature_names_path))


def test_no_forbidden_features_in_loaded_model():
    """Guardrail: deployed feature list must never contain State_*, Region_*, Survey_*, Risk_Score, or Risk_Tier."""
    if not ml_service.is_loaded:
        pytest.skip("Verified ML bundle (winning_model.pkl) not yet synced to backend/app/ml/")
    feat.assert_no_forbidden_features(ml_service.feature_names)


def test_ml_prediction_high_risk():
    """Test that a high-risk profile returns calibrated probability, dynamic threshold, and K-Means segment."""
    if not ml_service.is_loaded:
        pytest.skip("Verified ML bundle (winning_model.pkl) not yet synced to backend/app/ml/")

    high_risk_patient = {
        "age_category": "75-79",
        "sex": "Male",
        "race": "White",
        "bmi": 34.0,
        "gen_health": "Poor",
        "physical_health": 25.0,
        "mental_health": 15.0,
        "sleep_time": 5.0,
        "diff_walking": "Yes",
        "stroke": "Yes",
        "diabetic": "Yes",
        "asthma": "Yes",
        "kidney_disease": "Yes",
        "skin_cancer": "No",
        "smoking": "Yes",
        "alcohol_drinking": "Yes",
        "physical_activity": "No",
    }

    result = ml_service.predict(high_risk_patient)
    assert 0.0 <= result["probability"] <= 1.0
    assert result["probability"] > result["threshold_used"]
    assert result["diagnosis"] == "POSITIVE"
    assert result["risk_score"] > 5.0
    assert result["risk_tier"] in ["High", "Critical"]
    assert abs(result["threshold_used"] - ml_service.threshold) < 1e-3
    if ml_service.kmeans_model is not None:
        assert 0 <= result["patient_segment"] <= 4
        assert result["patient_segment_label"] != "Unavailable (K-Means artifact missing)"
    if ml_service.explainer is not None:
        assert len(result["shap_values"]) > 0


def test_ml_prediction_low_risk():
    """Test that a young, healthy profile gets a negative diagnosis and Option C low risk score."""
    if not ml_service.is_loaded:
        pytest.skip("Verified ML bundle (winning_model.pkl) not yet synced to backend/app/ml/")

    low_risk_patient = {
        "age_category": "18-24",
        "sex": "Female",
        "race": "White",
        "bmi": 21.5,
        "gen_health": "Excellent",
        "physical_health": 0.0,
        "mental_health": 0.0,
        "sleep_time": 8.0,
        "diff_walking": "No",
        "stroke": "No",
        "diabetic": "No",
        "asthma": "No",
        "kidney_disease": "No",
        "skin_cancer": "No",
        "smoking": "No",
        "alcohol_drinking": "No",
        "physical_activity": "Yes",
    }

    result = ml_service.predict(low_risk_patient)
    assert 0.0 <= result["probability"] <= 1.0
    assert result["probability"] < result["threshold_used"]
    assert result["risk_score"] < 2.5
    assert result["diagnosis"] == "NEGATIVE"
    assert result["risk_tier"] == "Low"
    assert abs(result["threshold_used"] - ml_service.threshold) < 1e-3
