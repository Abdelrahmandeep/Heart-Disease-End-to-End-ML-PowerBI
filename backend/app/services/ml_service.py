"""
ML Service — Model Loading, Prediction, and SHAP Explanations
=============================================================
Core service that loads the trained LightGBM V2 model and provides
heart disease predictions with SHAP explanations.
"""

import os
import joblib
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class MLService:
    """
    Singleton service for ML model inference.
    Loaded once at app startup via FastAPI lifespan.
    """

    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.num_cols = None
        self.explainer = None
        self.is_loaded = False

    def load_model(self, model_path: str, scaler_path: str, feature_names_path: str):
        """Load the trained model, scaler, and feature names."""
        try:
            self.model = joblib.load(model_path)
            self.scaler = joblib.load(scaler_path)
            self.feature_names = joblib.load(feature_names_path)

            # Try loading num_cols if present
            num_cols_path = os.path.join(os.path.dirname(model_path), "num_cols.pkl")
            if os.path.exists(num_cols_path):
                self.num_cols = joblib.load(num_cols_path)
            else:
                self.num_cols = [
                    'Age_Numeric', 'PhysicalHealth', 'MentalHealth', 'SleepTime',
                    'Risk_Score', 'Lifestyle_Score', 'Health_Score', 'Comorbidity_Count',
                    'State_HD_Prevalence', 'State_Obesity_Rate', 'State_Smoking_Rate',
                    'State_Uninsured_Rate', 'State_Median_Income_K', 'State_Health_Rank',
                    'Comorbidity_Age'
                ]

            # Initialize SHAP TreeExplainer
            import shap
            self.explainer = shap.TreeExplainer(self.model)

            self.is_loaded = True
            logger.info(f"✅ ML model loaded successfully from {model_path}")
            logger.info(f"   Features: {len(self.feature_names)}")
        except Exception as e:
            logger.error(f"❌ Failed to load ML model: {e}")
            self.is_loaded = False
            raise

    def _engineer_features(self, patient_data: dict) -> pd.DataFrame:
        """
        Apply the exact same feature engineering as the V2 training pipeline.
        Transforms raw patient input into model-ready features.
        """
        df = pd.DataFrame([patient_data])

        # ── 1. Age Processing ─────────────────────────────────────────
        age_map = {
            "18-24": 21, "25-29": 27, "30-34": 32, "35-39": 37,
            "40-44": 42, "45-49": 47, "50-54": 52, "55-59": 57,
            "60-64": 62, "65-69": 67, "70-74": 72, "75-79": 77,
            "80 or older": 82,
        }
        raw_age = str(df.get("age_category", ["50-54"])[0] if "age_category" in df else df.get("AgeCategory", ["50-54"])[0])
        age_numeric = age_map.get(raw_age, 50)
        df["Age_Numeric"] = age_numeric

        # Age Group ordinal (Young: 0, Middle: 1, Senior: 2, Elderly: 3)
        if age_numeric < 35:
            df["Age_Group"] = 0
            age_group_name = "Young"
        elif age_numeric < 55:
            df["Age_Group"] = 1
            age_group_name = "Middle"
        elif age_numeric < 70:
            df["Age_Group"] = 2
            age_group_name = "Senior"
        else:
            df["Age_Group"] = 3
            age_group_name = "Elderly"

        # ── 2. BMI Processing ─────────────────────────────────────────
        bmi = float(df["bmi"].iloc[0] if "bmi" in df else 28.0)
        df["BMI"] = bmi

        if bmi < 18.5:
            bmi_risk_score = 0.3
        elif bmi < 25.0:
            bmi_risk_score = 0.0
        elif bmi < 30.0:
            bmi_risk_score = 0.3
        elif bmi < 35.0:
            bmi_risk_score = 0.7
        elif bmi < 40.0:
            bmi_risk_score = 1.0
        else:
            bmi_risk_score = 1.5

        # ── 3. Binary Encodings (1/0) ──────────────────────────────────
        def get_binary(field_name: str, default: str = "No") -> int:
            val = str(df.get(field_name, [default])[0]).strip().lower()
            return 1 if val == "yes" else 0

        df["Smoking"] = get_binary("smoking")
        df["AlcoholDrinking"] = get_binary("alcohol_drinking")
        df["Stroke"] = get_binary("stroke")
        df["DiffWalking"] = get_binary("diff_walking")
        df["PhysicalActivity"] = get_binary("physical_activity", default="Yes")
        df["Asthma"] = get_binary("asthma")
        df["KidneyDisease"] = get_binary("kidney_disease")
        df["SkinCancer"] = get_binary("skin_cancer")

        # Sex (Male: 1, Female: 0)
        sex_raw = str(df.get("sex", ["Male"])[0]).strip().lower()
        df["Sex"] = 1 if sex_raw == "male" else 0

        # Diabetic
        diab_raw = str(df.get("diabetic", ["No"])[0]).strip().lower()
        df["Diabetic_Binary"] = 1 if diab_raw in ["yes", "yes (during pregnancy)"] else 0

        # ── 4. Health Metrics ─────────────────────────────────────────
        phys_health = float(df.get("physical_health", [0])[0])
        ment_health = float(df.get("mental_health", [0])[0])
        sleep_time = float(df.get("sleep_time", [7])[0])

        df["PhysicalHealth"] = phys_health
        df["MentalHealth"] = ment_health
        df["SleepTime"] = sleep_time

        # GenHealth ordinal (Poor: 0 to Excellent: 4)
        health_map = {"poor": 0, "fair": 1, "good": 2, "very good": 3, "excellent": 4}
        gen_raw = str(df.get("gen_health", ["Good"])[0]).strip().lower()
        gen_ordinal = health_map.get(gen_raw, 2)
        df["GenHealth"] = gen_ordinal

        # Sleep Quality ordinal (Short: 0, Optimal: 1, Long/Excessive: 2)
        if sleep_time < 7:
            df["Sleep_Quality"] = 0
        elif sleep_time <= 9:
            df["Sleep_Quality"] = 1
        else:
            df["Sleep_Quality"] = 2

        # ── 5. Comorbidities ──────────────────────────────────────────
        comorbidity_cols = ["Stroke", "Diabetic_Binary", "Asthma", "KidneyDisease", "SkinCancer", "DiffWalking"]
        cc = sum(df[c].iloc[0] for c in comorbidity_cols)
        df["Comorbidity_Count"] = cc

        # Comorbidity Level ordinal (None: 0, Low: 1, Moderate: 2, High: 3)
        if cc == 0:
            df["Comorbidity_Level"] = 0
        elif cc == 1:
            df["Comorbidity_Level"] = 1
        elif cc == 2:
            df["Comorbidity_Level"] = 2
        else:
            df["Comorbidity_Level"] = 3

        # ── 6. Risk Score (0-10) ──────────────────────────────────────
        risk = 0.0
        risk += df["Smoking"].iloc[0] * 1.5
        risk += df["Diabetic_Binary"].iloc[0] * 1.5
        risk += df["Stroke"].iloc[0] * 1.5
        risk += bmi_risk_score * 1.5
        risk += min((age_numeric - 18) / 62, 1.0) * 1.5
        risk += (1 - df["PhysicalActivity"].iloc[0]) * 0.5
        risk += df["AlcoholDrinking"].iloc[0] * 0.5
        risk += min(cc / 3, 1.0) * 1.5
        risk_score = round(min(risk, 10.0), 2)
        df["Risk_Score"] = risk_score

        # Risk Tier ordinal (Low: 0, Medium: 1, High: 2, Critical: 3)
        if risk_score <= 2.5:
            df["Risk_Tier"] = 0
            risk_tier_label = "Low"
        elif risk_score <= 5.0:
            df["Risk_Tier"] = 1
            risk_tier_label = "Medium"
        elif risk_score <= 7.5:
            df["Risk_Tier"] = 2
            risk_tier_label = "High"
        else:
            df["Risk_Tier"] = 3
            risk_tier_label = "Critical"

        # ── 7. Lifestyle Score (0-100) ────────────────────────────────
        ls = 0.0
        ls += df["PhysicalActivity"].iloc[0] * 25
        ls += (1 if 7 <= sleep_time <= 9 else 0) * 25
        ls += (1 - df["Smoking"].iloc[0]) * 30
        ls += (1 - df["AlcoholDrinking"].iloc[0]) * 20
        df["Lifestyle_Score"] = ls

        # Lifestyle Category ordinal (Poor: 0, Fair: 1, Good: 2, Excellent: 3)
        if ls < 40:
            df["Lifestyle_Category"] = 0
        elif ls < 70:
            df["Lifestyle_Category"] = 1
        elif ls < 90:
            df["Lifestyle_Category"] = 2
        else:
            df["Lifestyle_Category"] = 3

        # ── 8. Health Score (4-26, matching trained scaler.pkl) ──────
        phys_inv = max(0, 1 - phys_health / 30)
        ment_inv = max(0, 1 - ment_health / 30)
        df["Health_Score"] = round(((gen_ordinal + 1) * 4 + phys_inv * 3 + ment_inv * 3), 2)

        # ── 9. State & Region Benchmarks (percentages matching scaler) ─
        df["State_HD_Prevalence"] = 7.79
        df["State_Obesity_Rate"] = 30.24
        df["State_Smoking_Rate"] = 15.77
        df["State_Uninsured_Rate"] = 8.91
        df["State_Median_Income_K"] = 65.05
        df["State_Health_Rank"] = 24.47

        # Race One-Hot
        race_val = str(df.get("race", ["White"])[0]).strip().lower()
        df["Race_Asian"] = 1 if "asian" in race_val else 0
        df["Race_Black"] = 1 if "black" in race_val else 0
        df["Race_Hispanic"] = 1 if "hispanic" in race_val else 0
        df["Race_Other"] = 1 if "other" in race_val or "american indian" in race_val else 0
        df["Race_White"] = 1 if "white" in race_val else 0

        # Region One-Hot (default Midwest baseline or provided)
        df["Region_Northeast"] = 0
        df["Region_South"] = 0
        df["Region_West"] = 0

        # ── 10. Interaction Features ──────────────────────────────────
        df["Smoke_Diabetes"] = df["Smoking"].iloc[0] * df["Diabetic_Binary"].iloc[0]
        df["Comorbidity_Age"] = cc * age_numeric
        df["Stroke_Kidney"] = df["Stroke"].iloc[0] * df["KidneyDisease"].iloc[0]

        # Metadata for UI
        df["_meta_risk_score"] = risk_score
        df["_meta_risk_tier"] = risk_tier_label
        df["_meta_age_numeric"] = age_numeric
        df["_meta_bmi"] = bmi
        df["_meta_comorbidity_count"] = cc

        return df

    def _prepare_model_input(self, df: pd.DataFrame) -> np.ndarray:
        """
        Select and order features to match the trained model,
        apply scaling, and return the feature array.
        """
        model_df = pd.DataFrame(index=df.index)

        for col in self.feature_names:
            if col in df.columns:
                model_df[col] = df[col].values
            else:
                model_df[col] = 0.0

        # Apply scaler to numeric columns
        if self.scaler and self.num_cols:
            scale_cols = [c for c in self.num_cols if c in model_df.columns]
            if scale_cols:
                try:
                    model_df[scale_cols] = self.scaler.transform(model_df[scale_cols])
                except Exception as e:
                    logger.warning(f"Scaler transformation error: {e}")

        return model_df.values.astype(np.float64)

    def predict(self, patient_data: dict) -> dict:
        """
        Full prediction pipeline:
        1. Feature engineering
        2. Model prediction
        3. Youden threshold application
        4. SHAP calculation
        5. Return structured result
        """
        if not self.is_loaded:
            raise RuntimeError("ML model not loaded")

        from app.config import get_settings
        settings = get_settings()

        # Step 1: Feature engineering
        df = self._engineer_features(patient_data)

        risk_score = float(df["_meta_risk_score"].iloc[0])
        risk_tier = str(df["_meta_risk_tier"].iloc[0])

        # Step 2: Prepare model input
        X = self._prepare_model_input(df)

        # Step 3: Model prediction
        probability = float(self.model.predict_proba(X)[0][1])

        # Step 4: Apply Youden's threshold (0.4922)
        prediction = 1 if probability >= settings.YOUDEN_THRESHOLD else 0
        diagnosis = "POSITIVE" if prediction == 1 else "NEGATIVE"

        # Step 5: Patient segment estimation
        segment, segment_label = self._estimate_segment(df)

        # Step 6: SHAP values
        shap_features, base_val = self._compute_shap(X)

        return {
            "probability": round(probability, 4),
            "prediction": prediction,
            "diagnosis": diagnosis,
            "threshold_used": settings.YOUDEN_THRESHOLD,
            "risk_score": risk_score,
            "risk_tier": risk_tier,
            "patient_segment": segment,
            "patient_segment_label": segment_label,
            "shap_values": shap_features,
            "base_value": base_val,
            "model_version": "v2",
        }

    def _estimate_segment(self, df: pd.DataFrame) -> tuple[int, str]:
        """
        Estimate K-Means patient segment based on risk profile.
        """
        age = df["_meta_age_numeric"].iloc[0]
        bmi = df["_meta_bmi"].iloc[0]
        cc = df["_meta_comorbidity_count"].iloc[0]
        rs = df["_meta_risk_score"].iloc[0]

        if age < 35 and cc < 1 and rs < 2:
            return 4, "Very Low Risk"
        elif age >= 55 and cc >= 2 and rs >= 4:
            return 3, "Very High Risk"
        elif bmi >= 35 and rs >= 2.5:
            return 0, "High Risk"
        elif age >= 55 and bmi < 28 and cc < 1:
            return 1, "Low Risk"
        else:
            return 2, "Moderate Risk"

    def _compute_shap(self, X: np.ndarray) -> tuple[list[dict], float]:
        """Compute SHAP values and return sorted feature contributions."""
        try:
            shap_values = self.explainer.shap_values(X)

            # Handle binary classification
            if isinstance(shap_values, list):
                sv = shap_values[1][0]
            elif shap_values.ndim == 3:
                sv = shap_values[0, :, 1]
            elif shap_values.ndim == 2:
                sv = shap_values[0]
            else:
                sv = shap_values

            # Base value
            if hasattr(self.explainer.expected_value, "__len__"):
                base_val = float(self.explainer.expected_value[1])
            else:
                base_val = float(self.explainer.expected_value)

            features = []
            for i, name in enumerate(self.feature_names):
                features.append({
                    "feature": name,
                    "value": float(X[0][i]),
                    "contribution": round(float(sv[i]), 4),
                })

            features.sort(key=lambda x: abs(x["contribution"]), reverse=True)
            return features[:15], base_val

        except Exception as e:
            logger.warning(f"SHAP computation failed: {e}")
            return [], 0.0


# ── Singleton Instance ──────────────────────────────────────────────────
ml_service = MLService()
