"""
Tests for ML Prediction Logic and Feature Engineering.
"""
import pytest
from app.services.ml_service import ml_service
import os

@pytest.fixture(scope="module", autouse=True)
def setup_ml_model():
    """Ensure ML model is loaded before tests."""
    app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_path = os.path.join(app_dir, "app", "ml", "best_model_v2.pkl")
    scaler_path = os.path.join(app_dir, "app", "ml", "scaler.pkl")
    feature_names_path = os.path.join(app_dir, "app", "ml", "feature_names.pkl")

    if os.path.exists(model_path):
        ml_service.load_model(model_path, scaler_path, feature_names_path)


def test_ml_prediction_high_risk():
    """Test that a high-risk profile gets a positive diagnosis."""
    if not ml_service.is_loaded:
        pytest.skip("ML model files not available")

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
    assert result["probability"] > 0.40
    assert result["risk_score"] > 5.0
    assert result["risk_tier"] in ["High", "Critical"]
    assert len(result["shap_values"]) > 0


def test_ml_prediction_low_risk():
    """Test that a young, healthy profile gets a negative diagnosis."""
    if not ml_service.is_loaded:
        pytest.skip("ML model files not available")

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
    assert result["probability"] < 0.30
    assert result["risk_score"] < 3.0
    assert result["diagnosis"] == "NEGATIVE"
    assert result["risk_tier"] == "Low"
