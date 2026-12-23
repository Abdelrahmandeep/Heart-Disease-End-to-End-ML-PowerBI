"""
Heart Disease Risk Screening — Streamlit App (Verified Pipeline Edition)
========================================================================
Uses the SINGLE shared root `features.py` (zero duplicated formulas).
Loads the verified primary artifact bundle from:
    outputs/verified/artifacts/primary/

Features:
  - Uses winning_model.pkl + optional calibrator.pkl
  - Uses validation-selected Youden's J threshold from winning_config.json
  - Uses saved train-only K-Means (kmeans_model.pkl + kmeans_scaler.pkl)
  - Computes local SHAP on the ACTUAL deployed winning model (never hardcoded XGBoost)
  - Displays verified metrics, CIs, ROC/PR/calibration curves, and SHAP/PDP/learning
    curves from final_verified_metrics.json (or shows a pending notice if
    RUN_FINAL_TEST=True has not been executed yet)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Ensure root features.py is importable
APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import features as feat  # noqa: E402

VERIFIED_DIR = APP_DIR / "outputs" / "verified"
ARTIFACTS_DIR = VERIFIED_DIR / "artifacts" / "primary"
FIGURES_DIR = VERIFIED_DIR / "figures" / "primary"

st.set_page_config(
    page_title="Heart Disease Risk Screening (Verified)",
    page_icon="🫀",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def load_verified_bundle():
    required = [
        ARTIFACTS_DIR / "winning_model.pkl",
        ARTIFACTS_DIR / "winner_scaler.pkl",
        ARTIFACTS_DIR / "winner_feature_names.pkl",
        ARTIFACTS_DIR / "winner_num_cols.pkl",
        ARTIFACTS_DIR / "winning_config.json",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        return None, missing

    model = joblib.load(ARTIFACTS_DIR / "winning_model.pkl")
    scaler = joblib.load(ARTIFACTS_DIR / "winner_scaler.pkl")
    feature_names = list(joblib.load(ARTIFACTS_DIR / "winner_feature_names.pkl"))
    num_cols = list(joblib.load(ARTIFACTS_DIR / "winner_num_cols.pkl"))
    feat.assert_no_forbidden_features(feature_names)

    config = json.loads((ARTIFACTS_DIR / "winning_config.json").read_text(encoding="utf-8"))
    cal_path = ARTIFACTS_DIR / "calibrator.pkl"
    calibrator = joblib.load(cal_path) if cal_path.exists() else None

    km_model, km_scaler, km_labels = None, None, {}
    km_m_path = ARTIFACTS_DIR / "kmeans_model.pkl"
    km_s_path = ARTIFACTS_DIR / "kmeans_scaler.pkl"
    km_meta_path = ARTIFACTS_DIR / "kmeans_metadata.json"
    if km_m_path.exists() and km_s_path.exists() and km_meta_path.exists():
        km_model = joblib.load(km_m_path)
        km_scaler = joblib.load(km_s_path)
        km_meta = json.loads(km_meta_path.read_text(encoding="utf-8"))
        km_labels = {int(k): str(v) for k, v in km_meta.get("cluster_id_to_label", {}).items()}

    metrics_path = VERIFIED_DIR / "final_verified_metrics.json"
    final_metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else None

    return {
        "model": model,
        "calibrator": calibrator,
        "scaler": scaler,
        "feature_names": feature_names,
        "num_cols": num_cols,
        "config": config,
        "kmeans_model": km_model,
        "kmeans_scaler": km_scaler,
        "kmeans_labels": km_labels,
        "final_metrics": final_metrics,
    }, []


bundle, missing_files = load_verified_bundle()

st.title("Heart Disease Risk Screening (Verified Pipeline)")
st.caption(
    "Classification of current self-reported heart disease status (CDC BRFSS 2020). "
    "Uses shared `features.py`, calibrated probabilities, validation-selected threshold, "
    "and train-only K-Means segmentation."
)

if bundle is None:
    st.error("Verified pipeline artifacts were not found. Run the notebooks first:")
    st.markdown(
        "1. `Machine Learning/Feature_Engineering_Heart_Disease.ipynb`\n"
        "2. `Machine Learning/heart_disease_project.ipynb` (`QUICK = False`, then `RUN_FINAL_TEST = True`)"
    )
    with st.expander("Missing files"):
        for f in missing_files:
            st.code(f)
    st.stop()

cfg = bundle["config"]
model_name = cfg.get("winning_model_name", "Unknown")
is_raw_baseline = bool(cfg.get("is_raw_baseline", False))
threshold = float(cfg.get("threshold_selection", {}).get("threshold", 0.5))
cal_method = cfg.get("calibration", {}).get("best_calibration_method", "none")

with st.sidebar:
    st.header("Active Verified Model")
    st.markdown(
        f"- **Model:** `{model_name}`\n"
        f"- **Features:** `{len(bundle['feature_names'])}`\n"
        f"- **Calibration:** `{cal_method}`\n"
        f"- **Threshold (val Youden J):** `{threshold:.4f}`"
    )
    st.markdown("---")
    st.header("Patient Inputs")

    age_category = st.selectbox("Age Category", list(feat.AGE_MIDPOINT_MAP.keys()), index=6)
    sex = st.selectbox("Sex", ["Male", "Female"])
    race = st.selectbox("Race", feat.RACE_CATEGORIES, index=feat.RACE_CATEGORIES.index("White"))

    bmi = st.slider("BMI", 12.0, 95.0, 28.0, 0.1)
    gen_health = st.selectbox("General Health", ["Excellent", "Very good", "Good", "Fair", "Poor"], index=2)
    physical_health = st.slider("Poor Physical Health Days (last 30)", 0, 30, 3)
    mental_health = st.slider("Poor Mental Health Days (last 30)", 0, 30, 3)
    sleep_time = st.slider("Sleep Hours / Night", 1, 24, 7)
    diff_walking = st.selectbox("Difficulty Walking", ["No", "Yes"])

    smoking = st.selectbox("Smoking (100+ cigarettes ever)", ["No", "Yes"])
    alcohol = st.selectbox("Heavy Alcohol Drinking", ["No", "Yes"])
    stroke = st.selectbox("History of Stroke", ["No", "Yes"])
    diabetic = st.selectbox("Diabetes Status", feat.DIABETIC_RAW_CATEGORIES, index=0)
    physical_activity = st.selectbox("Physical Activity (last 30 days)", ["Yes", "No"])
    asthma = st.selectbox("Asthma", ["No", "Yes"])
    kidney_disease = st.selectbox("Kidney Disease", ["No", "Yes"])
    skin_cancer = st.selectbox("Skin Cancer", ["No", "Yes"])

    predict_btn = st.button("Evaluate Screening Risk", type="primary", use_container_width=True)

tab_pred, tab_perf, tab_about = st.tabs(["Screening", "Verified Model Performance", "Methodology Notes"])

with tab_pred:
    if predict_btn:
        payload = {
            "BMI": bmi,
            "Smoking": smoking,
            "AlcoholDrinking": alcohol,
            "Stroke": stroke,
            "PhysicalHealth": physical_health,
            "MentalHealth": mental_health,
            "DiffWalking": diff_walking,
            "Sex": sex,
            "AgeCategory": age_category,
            "Race": race,
            "Diabetic": diabetic,
            "PhysicalActivity": physical_activity,
            "GenHealth": gen_health,
            "SleepTime": sleep_time,
            "Asthma": asthma,
            "KidneyDisease": kidney_disease,
            "SkinCancer": skin_cancer,
        }
        df_raw = feat.patient_dict_to_dataframe(payload)
        df_eng = feat.engineer_features(df_raw)

        if is_raw_baseline:
            X_in, _ = feat.get_raw_baseline_matrix(df_raw)
        else:
            X_in = feat.get_model_matrix(df_eng, bundle["feature_names"])

        X_scaled = X_in.copy()
        X_scaled[bundle["num_cols"]] = bundle["scaler"].transform(X_scaled[bundle["num_cols"]])

        if bundle["calibrator"] is not None:
            prob = float(bundle["calibrator"].predict_proba(X_scaled)[0][1])
        else:
            prob = float(bundle["model"].predict_proba(X_scaled)[0][1])

        is_pos = prob >= threshold
        risk_score = float(df_eng["Risk_Score"].iloc[0])
        risk_tier = str(df_eng["Risk_Tier"].iloc[0])

        if bundle["kmeans_model"] is not None:
            X_cl = bundle["kmeans_scaler"].transform(df_eng[feat.CLUSTER_COLS].to_numpy(dtype=float))
            seg_id = int(bundle["kmeans_model"].predict(X_cl)[0])
            seg_label = bundle["kmeans_labels"].get(seg_id, f"Segment {seg_id}")
        else:
            seg_id, seg_label = -1, "Unavailable"

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Predicted Probability", f"{prob * 100:.2f}%", f"Threshold: {threshold * 100:.2f}%")
        c2.metric("Classification", "POSITIVE" if is_pos else "NEGATIVE")
        c3.metric("Risk Score (Option C)*", f"{risk_score:.2f} / 10", risk_tier)
        c4.metric("K-Means Segment", seg_label, f"Cluster {seg_id}" if seg_id >= 0 else "")
        st.caption("*Option C `Risk_Score` is for display, BI, and K-Means segmentation only; it is NOT a model input feature.")

        st.subheader(f"Local SHAP Explanation ({model_name})")
        if model_name in ("LightGBM", "XGBoost", "Random_Forest"):
            try:
                import shap

                explainer = shap.TreeExplainer(bundle["model"])
                sv = explainer.shap_values(X_scaled)
                if isinstance(sv, list):
                    sv_row = sv[1][0]
                elif getattr(sv, "ndim", 2) == 3:
                    sv_row = sv[0, :, 1]
                elif getattr(sv, "ndim", 2) == 2:
                    sv_row = sv[0]
                else:
                    sv_row = sv

                imp = pd.DataFrame({
                    "feature": bundle["feature_names"],
                    "shap_value": sv_row,
                })
                imp["abs_val"] = imp["shap_value"].abs()
                imp = imp.sort_values("abs_val", ascending=False).head(12).sort_values("shap_value")
                colors = ["#E74C3C" if v > 0 else "#3498DB" for v in imp["shap_value"]]
                fig = go.Figure(go.Bar(x=imp["shap_value"], y=imp["feature"], orientation="h", marker_color=colors))
                fig.update_layout(
                    title=f"Top Feature Contributions — {model_name}",
                    xaxis_title="SHAP value (impact on log-odds / score)",
                    height=440,
                )
                st.plotly_chart(fig, use_container_width=True)
            except Exception as exc:
                st.warning(f"SHAP explanation unavailable: {exc}")
        else:
            st.info(f"Local TreeExplainer SHAP is only configured for tree models; active model is `{model_name}`.")
    else:
        st.info("Fill in the patient inputs in the sidebar and click **Evaluate Screening Risk**.")

with tab_perf:
    fm = bundle["final_metrics"]
    if fm and "primary" in fm:
        prim = fm["primary"]
        st.subheader(f"Primary Held-Out Test Results — {prim['winning_model_name']}")
        m = prim["metrics_calibrated_youden"]
        cis = prim["bootstrap_95_cis_calibrated_youden"]
        cols = st.columns(4)
        cols[0].metric("ROC-AUC", f"{m['roc_auc']:.4f}", f"[{cis['roc_auc']['ci_low_95']:.4f}, {cis['roc_auc']['ci_high_95']:.4f}]")
        cols[1].metric("PR-AUC", f"{m['pr_auc']:.4f}", f"[{cis['pr_auc']['ci_low_95']:.4f}, {cis['pr_auc']['ci_high_95']:.4f}]")
        cols[2].metric("Recall (Sens.)", f"{m['recall']:.4f}", f"[{cis['recall']['ci_low_95']:.4f}, {cis['recall']['ci_high_95']:.4f}]")
        cols[3].metric("Brier Score", f"{m['brier']:.4f}", f"[{cis['brier']['ci_low_95']:.4f}, {cis['brier']['ci_high_95']:.4f}]")

        comp_csv = VERIFIED_DIR / "primary_final_model_comparison.csv"
        if comp_csv.exists():
            st.markdown("### All Models (Test Set, threshold = 0.50)")
            st.dataframe(pd.read_csv(comp_csv), use_container_width=True)

        for img_name, caption in [
            ("fig_roc_curves.png", "ROC Curves (Held-Out Test)"),
            ("fig_pr_curve.png", "Precision-Recall Curve"),
            ("fig_confusion_matrix.png", "Confusion Matrix (Calibrated @ Validation Youden Threshold)"),
            ("fig_calibration_curve.png", "Calibration Curve"),
            ("fig_shap_bar.png", "Global SHAP Importance (Final Model)"),
            ("fig_pdp_final.png", "Partial Dependence Plots (Final Model)"),
            ("fig_learning_curve_final.png", "Group-Aware Learning Curve (Final Model)"),
        ]:
            fp = FIGURES_DIR / img_name
            if fp.exists():
                st.image(str(fp), caption=caption, use_container_width=True)
    else:
        st.warning(
            "Final held-out test metrics (`final_verified_metrics.json`) have not been generated yet. "
            "Run `heart_disease_project.ipynb` with `RUN_FINAL_TEST = True` to populate this tab."
        )

with tab_about:
    st.markdown(
        """
        - **Source:** CDC BRFSS 2020 (`heart_2020_cleaned.csv`, sole training source).
        - **Task framing:** Classification of *current self-reported* heart disease status (screening triage, not standalone diagnosis or future incident prediction).
        - **Leakage controls:** Group-aware 70/15/15 split on all 17 raw predictors; synthetic `State_*`, `Region_*`, `Survey_*` excluded from ML; Option C `Risk_Score`/`Risk_Tier` excluded from ML; scaler, SMOTE (in CV folds), and K-Means fitted on training data only; calibration and threshold selected on validation only.
        - **Single source of truth:** All feature formulas live in root `features.py`.
        """
    )
