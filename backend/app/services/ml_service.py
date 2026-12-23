"""
ML Service — Verified Model Loading, Calibration, K-Means & SHAP
================================================================
Uses the single shared root `features.py` for 100% train-serve parity.
Loads:
  - winning_model.pkl
  - calibrator.pkl (optional — loaded if calibration beat 'none' on val)
  - scaler.pkl, feature_names.pkl, num_cols.pkl
  - kmeans_model.pkl, kmeans_scaler.pkl, kmeans_metadata.json (train-only K-Means)
  - winning_config.json (threshold, model name, feature schema, calibration method)
  - final_verified_metrics.json & feature_importance_final.csv (optional analytics)
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

# Ensure the single shared root features.py is importable both on host and in Docker (/app/shared)
for _candidate in (
    "/app/shared",
    str(Path(__file__).resolve().parents[3]),
):
    if _candidate not in sys.path and os.path.exists(os.path.join(_candidate, "features.py")):
        sys.path.insert(0, _candidate)

import features as feat  # noqa: E402

logger = logging.getLogger(__name__)


class MLService:
    """Singleton service for verified ML inference, calibration, K-Means, and SHAP."""

    def __init__(self):
        self.model = None
        self.calibrator = None
        self.scaler = None
        self.feature_names: list[str] = []
        self.num_cols: list[str] = []
        self.kmeans_model = None
        self.kmeans_scaler = None
        self.cluster_id_to_label: dict[int, str] = {}
        self.winning_config: dict = {}
        self.final_metrics: dict = {}
        self.feature_importance: list[dict] = []
        self.model_name: str = "unloaded"
        self.model_version: str = "verified"
        self.is_raw_baseline: bool = False
        self.threshold: float = 0.5
        self.explainer = None
        self.ml_dir: str | None = None
        self.is_loaded: bool = False

    def load_model(self, model_path: str, scaler_path: str, feature_names_path: str):
        """Load verified model bundle, calibrator, K-Means, config, and SHAP explainer."""
        try:
            ml_dir = os.path.dirname(os.path.abspath(model_path))
            self.ml_dir = ml_dir

            self.model = joblib.load(model_path)
            self.scaler = joblib.load(scaler_path)
            self.feature_names = list(joblib.load(feature_names_path))
            feat.assert_no_forbidden_features(self.feature_names)

            # Config (single source of truth for threshold & metadata)
            cfg_path = os.path.join(ml_dir, "winning_config.json")
            if os.path.exists(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as f:
                    self.winning_config = json.load(f)
                self.model_name = str(self.winning_config.get("winning_model_name", "verified_model"))
                self.is_raw_baseline = bool(self.winning_config.get("is_raw_baseline", False))
                self.threshold = float(
                    self.winning_config.get("threshold_selection", {}).get("threshold", 0.5)
                )
                self.model_version = f"verified-{self.winning_config.get('mode', 'primary')}"
                self.num_cols = list(self.winning_config.get("num_cols", []))
            else:
                self.winning_config = {}
                self.model_name = type(self.model).__name__
                self.is_raw_baseline = False
                self.threshold = 0.5
                self.model_version = "verified"

            if not self.num_cols:
                num_cols_path = os.path.join(ml_dir, "num_cols.pkl")
                if os.path.exists(num_cols_path):
                    self.num_cols = list(joblib.load(num_cols_path))
                else:
                    self.num_cols = [c for c in feat.NUM_COLS if c in self.feature_names]

            # Optional calibrator (present when sigmoid/isotonic beat 'none' on validation)
            cal_path = os.path.join(ml_dir, "calibrator.pkl")
            self.calibrator = joblib.load(cal_path) if os.path.exists(cal_path) else None

            # Train-only K-Means artifacts
            km_model_path = os.path.join(ml_dir, "kmeans_model.pkl")
            km_scaler_path = os.path.join(ml_dir, "kmeans_scaler.pkl")
            km_meta_path = os.path.join(ml_dir, "kmeans_metadata.json")
            if all(os.path.exists(p) for p in (km_model_path, km_scaler_path, km_meta_path)):
                self.kmeans_model = joblib.load(km_model_path)
                self.kmeans_scaler = joblib.load(km_scaler_path)
                with open(km_meta_path, "r", encoding="utf-8") as f:
                    km_meta = json.load(f)
                self.cluster_id_to_label = {
                    int(k): str(v) for k, v in km_meta.get("cluster_id_to_label", {}).items()
                }
            else:
                self.kmeans_model = None
                self.kmeans_scaler = None
                self.cluster_id_to_label = {}
                logger.warning("K-Means artifacts not found in %s; segment will be 'Unavailable'.", ml_dir)

            # Optional verified evaluation metrics & feature importances for /api/analytics/*
            metrics_path = os.path.join(ml_dir, "final_verified_metrics.json")
            if os.path.exists(metrics_path):
                with open(metrics_path, "r", encoding="utf-8") as f:
                    self.final_metrics = json.load(f)
            else:
                self.final_metrics = {}

            fi_path = os.path.join(ml_dir, "feature_importance_final.csv")
            if os.path.exists(fi_path):
                fi_df = pd.read_csv(fi_path).head(15)
                self.feature_importance = [
                    {
                        "feature": str(row["feature"]),
                        "importance": round(float(row["mean_abs_shap"]), 6),
                        "rank": int(row["rank"]),
                    }
                    for _, row in fi_df.iterrows()
                ]
            else:
                self.feature_importance = []

            # Initialize SHAP explainer matching the ACTUAL deployed winning model
            self.explainer = self._init_explainer()

            self.is_loaded = True
            logger.info(
                "Loaded verified model '%s' from %s | features=%d | calibrated=%s | threshold=%.4f | kmeans=%s",
                self.model_name,
                model_path,
                len(self.feature_names),
                self.calibrator is not None,
                self.threshold,
                self.kmeans_model is not None,
            )
        except Exception as e:
            logger.error("Failed to load verified ML bundle: %s", e)
            self.is_loaded = False
            raise

    def _init_explainer(self):
        try:
            import shap

            if self.model_name in ("LightGBM", "XGBoost", "Random_Forest"):
                return shap.TreeExplainer(self.model)
            return None
        except Exception as e:
            logger.warning("Could not initialize SHAP TreeExplainer for %s: %s", self.model_name, e)
            return None

    def _prepare_frames(self, patient_data: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Build (df_eng_full, X_model_scaled) using the single shared features.py."""
        df_raw = feat.patient_dict_to_dataframe(patient_data)
        df_eng = feat.engineer_features(df_raw)

        if self.is_raw_baseline:
            X_model, _ = feat.get_raw_baseline_matrix(df_raw)
        else:
            X_model = feat.get_model_matrix(df_eng, self.feature_names)

        X_scaled = X_model.copy()
        if self.scaler is not None and self.num_cols:
            X_scaled[self.num_cols] = self.scaler.transform(X_scaled[self.num_cols])
        return df_eng, X_scaled

    def _predict_segment_kmeans(self, df_eng: pd.DataFrame) -> tuple[int, str]:
        """Assign patient segment using the saved train-only K-Means model (no if/else rules)."""
        if self.kmeans_model is None or self.kmeans_scaler is None:
            return -1, "Unavailable (K-Means artifact missing)"
        X_cl = df_eng[feat.CLUSTER_COLS].to_numpy(dtype=float)
        X_cl_sc = self.kmeans_scaler.transform(X_cl)
        cid = int(self.kmeans_model.predict(X_cl_sc)[0])
        return cid, self.cluster_id_to_label.get(cid, f"Segment {cid}")

    def predict(self, patient_data: dict) -> dict:
        """Full verified prediction pipeline using features.py, calibrator, Youden threshold & K-Means."""
        if not self.is_loaded:
            raise RuntimeError("ML model not loaded")

        df_eng, X_scaled = self._prepare_frames(patient_data)

        # Display/BI/segmentation-only Risk_Score (Option C — NOT in model features)
        risk_score = float(df_eng["Risk_Score"].iloc[0])
        risk_tier = str(df_eng["Risk_Tier"].iloc[0])

        # Calibrated probability (falls back to raw predict_proba only if calibrator absent)
        if self.calibrator is not None:
            probability = float(self.calibrator.predict_proba(X_scaled)[0][1])
        else:
            probability = float(self.model.predict_proba(X_scaled)[0][1])

        prediction = 1 if probability >= self.threshold else 0
        diagnosis = "POSITIVE" if prediction == 1 else "NEGATIVE"

        segment_id, segment_label = self._predict_segment_kmeans(df_eng)
        shap_features, base_val = self._compute_shap(X_scaled)

        return {
            "probability": round(probability, 4),
            "prediction": prediction,
            "diagnosis": diagnosis,
            "threshold_used": round(self.threshold, 4),
            "risk_score": risk_score,
            "risk_tier": risk_tier,
            "patient_segment": segment_id,
            "patient_segment_label": segment_label,
            "shap_values": shap_features,
            "base_value": base_val,
            "model_version": self.model_version,
        }

    def _compute_shap(self, X_scaled: pd.DataFrame) -> tuple[list[dict], float]:
        """Compute local SHAP values on the actual deployed winning model."""
        if self.explainer is None:
            return [], 0.0
        try:
            shap_values = self.explainer.shap_values(X_scaled)
            if isinstance(shap_values, list):
                sv = shap_values[1][0]
            elif getattr(shap_values, "ndim", 2) == 3:
                sv = shap_values[0, :, 1]
            elif getattr(shap_values, "ndim", 2) == 2:
                sv = shap_values[0]
            else:
                sv = shap_values

            ev = self.explainer.expected_value
            if hasattr(ev, "__len__"):
                base_val = float(ev[1] if len(ev) > 1 else ev[0])
            else:
                base_val = float(ev)

            features_list = [
                {
                    "feature": name,
                    "value": float(X_scaled.iloc[0, i]),
                    "contribution": round(float(sv[i]), 4),
                }
                for i, name in enumerate(self.feature_names)
            ]
            features_list.sort(key=lambda x: abs(x["contribution"]), reverse=True)
            return features_list[:15], base_val
        except Exception as e:
            logger.warning("SHAP computation failed: %s", e)
            return [], 0.0


# ── Singleton Instance ──────────────────────────────────────────────────
ml_service = MLService()
