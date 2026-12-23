"""
Manual Smoke Check for Verified ML Service Inference.
"""
import os
import sys

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from app.services.ml_service import ml_service

model_path = os.path.join(backend_dir, "app", "ml", "winning_model.pkl")
scaler_path = os.path.join(backend_dir, "app", "ml", "scaler.pkl")
feature_names_path = os.path.join(backend_dir, "app", "ml", "feature_names.pkl")

if not os.path.exists(model_path):
    print(f"Verified model not found at {model_path}.")
    print("Run the full notebooks with RUN_FINAL_TEST=True and SYNC_TO_BACKEND=True first.")
    sys.exit(0)

print(f"Loading verified bundle from: {model_path}")
ml_service.load_model(model_path, scaler_path, feature_names_path)

sample_patient = {
    "age_category": "55-59",
    "sex": "Male",
    "race": "White",
    "bmi": 28.5,
    "gen_health": "Good",
    "physical_health": 5.0,
    "mental_health": 3.0,
    "sleep_time": 7.0,
    "diff_walking": "No",
    "stroke": "No",
    "diabetic": "No",
    "asthma": "No",
    "kidney_disease": "No",
    "skin_cancer": "No",
    "smoking": "Yes",
    "alcohol_drinking": "No",
    "physical_activity": "Yes",
}

print("\n--- Running Verified Prediction ---")
result = ml_service.predict(sample_patient)
print(f"Model:          {ml_service.model_name}")
print(f"Probability:    {result['probability']} (calibrated={ml_service.calibrator is not None})")
print(f"Threshold used: {result['threshold_used']}")
print(f"Prediction:     {result['prediction']} ({result['diagnosis']})")
print(f"Risk Score (C): {result['risk_score']} ({result['risk_tier']}) [display/BI/segmentation only]")
print(f"K-Means Seg:    {result['patient_segment']} — {result['patient_segment_label']}")
print("Top 5 SHAP features:")
for f in result["shap_values"][:5]:
    print(f"  {f['feature']}: {f['contribution']:+.4f} (scaled value: {f['value']:.2f})")
