"""
Test ML Service Inference directly.
"""
import sys
import os
import joblib

# Add backend to path
backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from app.services.ml_service import ml_service

model_path = os.path.join(backend_dir, "app", "ml", "best_model_v2.pkl")
scaler_path = os.path.join(backend_dir, "app", "ml", "scaler.pkl")
feature_names_path = os.path.join(backend_dir, "app", "ml", "feature_names.pkl")

print(f"Loading from: {model_path}")
ml_service.load_model(model_path, scaler_path, feature_names_path)

# Test patient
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

print("\n--- Running Prediction ---")
result = ml_service.predict(sample_patient)
print(f"Probability: {result['probability']}")
print(f"Prediction: {result['prediction']}")
print(f"Diagnosis: {result['diagnosis']}")
print(f"Risk Score: {result['risk_score']}")
print(f"Risk Tier: {result['risk_tier']}")
print(f"Segment: {result['patient_segment_label']}")
print(f"Top 5 SHAP features:")
for f in result['shap_values'][:5]:
    print(f"  {f['feature']}: {f['contribution']:+.4f} (value: {f['value']:.2f})")
