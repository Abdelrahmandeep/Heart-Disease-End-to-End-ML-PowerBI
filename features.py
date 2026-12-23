"""
features.py — Single Source of Truth for Feature Engineering & Encoding
=======================================================================
Shared across:
  - Machine Learning/heart_disease_project.ipynb (self-contained training notebook)
  - Machine Learning/Feature_Engineering_Heart_Disease.ipynb (optional EDA/inspection notebook)
  - Machine Learning/app.py (Streamlit app)
  - backend/app/services/ml_service.py (FastAPI backend)

Design decisions (approved in Phase 1):
  1. Sole training source is heart_2020_cleaned.csv (18 raw columns).
  2. Risk_Score uses Option C (continuous age + stepped BMI risk, capped at 10).
     Risk_Score and Risk_Tier are DISPLAY, BI, and SEGMENTATION ONLY.
     They are strictly EXCLUDED from MODEL_FEATURE_COLS.
  3. Synthetic State_*, Region_*, and Survey_* columns are strictly EXCLUDED
     from MODEL_FEATURE_COLS (Power BI / DW enrichment only).
  4. Age_Group ('Elderly (70+)') and BMI_Category (WHO 6 classes including
     Obese Class III / legacy 'Extreme Obese') are cleanly encoded with NO
     silent NaN-to-median fallback.
  5. Comorbidity_Count sums 6 conditions including DiffWalking (matching
     heart_disease_project_full.xlsx and Option C).
  6. Health_Score uses the [4, 26] scale; Lifestyle_Score uses [0, 100];
     Sleep_Quality uses <7 / 7-9 / >9 hours.
  7. Duplicate predictor vectors are assigned deterministic group IDs on the
     17 raw predictor columns so train/val/test splits and CV folds never
     place identical profiles on opposite sides of a boundary.
"""

from __future__ import annotations

from typing import Iterable
import numpy as np
import pandas as pd

# ═══════════════════════════════════════════════════════════════════════════
# 1. Canonical Column Definitions
# ═══════════════════════════════════════════════════════════════════════════

RAW_TARGET = "HeartDisease"

RAW_PREDICTOR_COLS: list[str] = [
    "BMI",
    "Smoking",
    "AlcoholDrinking",
    "Stroke",
    "PhysicalHealth",
    "MentalHealth",
    "DiffWalking",
    "Sex",
    "AgeCategory",
    "Race",
    "Diabetic",
    "PhysicalActivity",
    "GenHealth",
    "SleepTime",
    "Asthma",
    "KidneyDisease",
    "SkinCancer",
]

RAW_ALL_COLS: list[str] = [RAW_TARGET] + RAW_PREDICTOR_COLS

BINARY_YES_NO_COLS: list[str] = [
    "Smoking",
    "AlcoholDrinking",
    "Stroke",
    "DiffWalking",
    "PhysicalActivity",
    "Asthma",
    "KidneyDisease",
    "SkinCancer",
]

COMORBIDITY_COLS: list[str] = [
    "Stroke",
    "Diabetic_Binary",
    "Asthma",
    "KidneyDisease",
    "SkinCancer",
    "DiffWalking",
]

# Nominal Race categories (sorted). drop_first=True drops
# 'American Indian/Alaskan Native' as the reference level.
RACE_CATEGORIES: list[str] = [
    "American Indian/Alaskan Native",
    "Asian",
    "Black",
    "Hispanic",
    "Other",
    "White",
]

RACE_OHE_COLS: list[str] = [f"Race_{r}" for r in RACE_CATEGORIES[1:]]

# Raw Diabetic categories for the raw-feature Logistic Regression baseline
DIABETIC_RAW_CATEGORIES: list[str] = [
    "No",
    "No, borderline diabetes",
    "Yes",
    "Yes (during pregnancy)",
]
DIABETIC_OHE_COLS: list[str] = [
    f"Diabetic_{d}" for d in DIABETIC_RAW_CATEGORIES[1:]
]

# Mappings
AGE_MIDPOINT_MAP: dict[str, int] = {
    "18-24": 21,
    "25-29": 27,
    "30-34": 32,
    "35-39": 37,
    "40-44": 42,
    "45-49": 47,
    "50-54": 52,
    "55-59": 57,
    "60-64": 62,
    "65-69": 67,
    "70-74": 72,
    "75-79": 77,
    "80 or older": 82,
}

AGE_GROUP_LABELS: list[str] = [
    "Young (18-34)",
    "Middle (35-54)",
    "Senior (55-69)",
    "Elderly (70+)",
]

AGE_GROUP_MAP: dict[str, int] = {
    "Young (18-34)": 0,
    "Middle (35-54)": 1,
    "Senior (55-69)": 2,
    "Elderly (70+)": 3,
}

# WHO 6-class BMI categories
BMI_CATEGORY_LABELS: list[str] = [
    "Underweight",
    "Normal Weight",
    "Overweight",
    "Obese Class I",
    "Obese Class II",
    "Obese Class III",
]

BMI_CATEGORY_MAP: dict[str, int] = {
    "Underweight": 0,
    "Normal Weight": 1,
    "Overweight": 2,
    "Obese Class I": 3,
    "Obese Class II": 4,
    "Obese Class III": 5,
}

BMI_RISK_LABEL_MAP: dict[str, str] = {
    "Underweight": "Medium",
    "Normal Weight": "Low",
    "Overweight": "Medium",
    "Obese Class I": "High",
    "Obese Class II": "Very High",
    "Obese Class III": "Critical",
}

BMI_RISK_ORDINAL_MAP: dict[str, int] = {
    "Low": 0,
    "Medium": 1,
    "High": 2,
    "Very High": 3,
    "Critical": 4,
}

GENHEALTH_MAP: dict[str, int] = {
    "Poor": 0,
    "Fair": 1,
    "Good": 2,
    "Very good": 3,
    "Excellent": 4,
}

COMORBIDITY_LEVEL_MAP: dict[str, int] = {
    "None": 0,
    "Low": 1,
    "Moderate": 2,
    "High": 3,
}

RISK_TIER_LABELS: list[str] = ["Low", "Medium", "High", "Critical"]

RISK_TIER_MAP: dict[str, int] = {
    "Low": 0,
    "Medium": 1,
    "High": 2,
    "Critical": 3,
}

LIFESTYLE_CATEGORY_MAP: dict[str, int] = {
    "Poor": 0,
    "Fair": 1,
    "Good": 2,
    "Excellent": 3,
}

SLEEP_QUALITY_MAP: dict[str, int] = {
    "Short": 0,
    "Optimal": 1,
    "Excessive": 2,
}

# Columns strictly excluded from ML model training
FORBIDDEN_FEATURE_PREFIXES: tuple[str, ...] = (
    "State_",
    "Region_",
    "Survey_",
)

FORBIDDEN_MODEL_COLS: set[str] = {
    "PatientID",
    "HeartDisease",
    "HeartDisease_Binary",
    "Risk_Score",
    "Risk_Tier",
    "Risk_Tier_Simplified",
    "BMI_Risk_Score",
    "ML_Probability",
    "ML_Prediction",
    "Patient_Segment",
    "Patient_Segment_Label",
    "State",
    "Region",
    "DateID",
}

# Exact deterministic feature set used for engineered ML models (34 features).
# No State_*, no Region_*, no Survey_*, no Risk_Score, no Risk_Tier.
MODEL_FEATURE_COLS: list[str] = [
    # Core raw-derived numeric/binary/ordinal (14)
    "BMI",
    "Smoking",
    "AlcoholDrinking",
    "Stroke",
    "PhysicalHealth",
    "MentalHealth",
    "DiffWalking",
    "Sex",
    "PhysicalActivity",
    "GenHealth",
    "SleepTime",
    "Asthma",
    "KidneyDisease",
    "SkinCancer",
    # Engineered patient & behavioral features (11)
    "Age_Numeric",
    "Age_Group",
    "BMI_Category",
    "BMI_Risk",
    "Diabetic_Binary",
    "Comorbidity_Count",
    "Comorbidity_Level",
    "Lifestyle_Score",
    "Lifestyle_Category",
    "Health_Score",
    "Sleep_Quality",
    # Race one-hot encoded (5; drop_first relative to American Indian/Alaskan Native)
    *RACE_OHE_COLS,
    # Clinical interaction terms (4)
    "Age_BMI_Interaction",
    "Smoke_Diabetes",
    "Comorbidity_Age",
    "Stroke_Kidney",
]

# Continuous / wide-range columns to standardize with StandardScaler (fit on train only)
NUM_COLS: list[str] = [
    "BMI",
    "Age_Numeric",
    "PhysicalHealth",
    "MentalHealth",
    "SleepTime",
    "Lifestyle_Score",
    "Health_Score",
    "Comorbidity_Count",
    "Age_BMI_Interaction",
    "Comorbidity_Age",
]

# BMI-related columns re-introduced relative to legacy V2 (for validation-only ablation)
BMI_RELATED_COLS: list[str] = [
    "BMI",
    "BMI_Category",
    "BMI_Risk",
    "Age_BMI_Interaction",
]

# 30-feature ablation matrix (MODEL_FEATURE_COLS minus BMI_RELATED_COLS)
MODEL_FEATURE_COLS_NO_BMI: list[str] = [
    c for c in MODEL_FEATURE_COLS if c not in BMI_RELATED_COLS
]

NUM_COLS_NO_BMI: list[str] = [
    c for c in NUM_COLS if c not in BMI_RELATED_COLS
]

# Raw-feature Logistic Regression baseline columns (no engineered composites/interactions)
RAW_BASELINE_FEATURE_COLS: list[str] = [
    "BMI",
    "Smoking",
    "AlcoholDrinking",
    "Stroke",
    "PhysicalHealth",
    "MentalHealth",
    "DiffWalking",
    "Sex",
    "Age_Ordinal_Raw",
    "PhysicalActivity",
    "GenHealth",
    "SleepTime",
    "Asthma",
    "KidneyDisease",
    "SkinCancer",
    *RACE_OHE_COLS,
    *DIABETIC_OHE_COLS,
]

RAW_BASELINE_NUM_COLS: list[str] = [
    "BMI",
    "PhysicalHealth",
    "MentalHealth",
    "SleepTime",
    "Age_Ordinal_Raw",
]

# Display, BI, and K-Means segmentation columns (NOT passed to supervised models)
DISPLAY_ONLY_COLS: list[str] = [
    "Risk_Score",
    "Risk_Tier",
    "BMI_Risk_Score",
    "Age_Group_Label",
    "BMI_Category_Label",
    "BMI_Risk_Label",
    "Comorbidity_Level_Label",
    "Lifestyle_Category_Label",
    "Sleep_Quality_Label",
]

# Unsupervised K-Means segmentation features (Risk_Score allowed per Phase 1 decision)
CLUSTER_COLS: list[str] = [
    "BMI",
    "Age_Numeric",
    "Risk_Score",
    "Comorbidity_Count",
    "Lifestyle_Score",
    "Health_Score",
]

# Mapping from FastAPI / frontend snake_case keys to BRFSS PascalCase keys
SNAKE_TO_PASCAL_MAP: dict[str, str] = {
    "bmi": "BMI",
    "smoking": "Smoking",
    "alcohol_drinking": "AlcoholDrinking",
    "stroke": "Stroke",
    "physical_health": "PhysicalHealth",
    "mental_health": "MentalHealth",
    "diff_walking": "DiffWalking",
    "sex": "Sex",
    "age_category": "AgeCategory",
    "race": "Race",
    "diabetic": "Diabetic",
    "physical_activity": "PhysicalActivity",
    "gen_health": "GenHealth",
    "sleep_time": "SleepTime",
    "asthma": "Asthma",
    "kidney_disease": "KidneyDisease",
    "skin_cancer": "SkinCancer",
    "heart_disease": "HeartDisease",
}

# ═══════════════════════════════════════════════════════════════════════════
# 2. Validation & Guardrails
# ═══════════════════════════════════════════════════════════════════════════


def assert_no_forbidden_features(feature_names: Iterable[str]) -> None:
    """
    Fail loudly if any synthetic geographic/temporal column, ID, target, or
    display-only Risk_Score/Risk_Tier leaks into a supervised model matrix.
    """
    bad: list[str] = []
    for col in feature_names:
        if col in FORBIDDEN_MODEL_COLS:
            bad.append(col)
        elif any(col.startswith(prefix) for prefix in FORBIDDEN_FEATURE_PREFIXES):
            bad.append(col)
    if bad:
        raise ValueError(
            f"Forbidden feature(s) detected in model matrix: {bad}. "
            "Remove State_*, Region_*, Survey_*, Risk_Score, Risk_Tier, "
            "PatientID, and target columns before training or inference."
        )


def normalize_legacy_xlsx_labels(df: pd.DataFrame) -> pd.DataFrame:
    """
    Read-only compatibility helper if inspecting legacy Excel exports.
    Fixes the two truncated/non-standard labels discovered in Phase 1 audit:
      - Age_Group:    'Elderly (70+'   -> 'Elderly (70+)'
      - BMI_Category: 'Extreme Obese'  -> 'Obese Class III'
                      'Normal'         -> 'Normal Weight'
                      'Obese'          -> 'Obese Class I'
    """
    out = df.copy()
    if "Age_Group" in out.columns:
        out["Age_Group"] = out["Age_Group"].replace({"Elderly (70+": "Elderly (70+)"})
    if "BMI_Category" in out.columns:
        out["BMI_Category"] = out["BMI_Category"].replace(
            {
                "Normal": "Normal Weight",
                "Obese": "Obese Class I",
                "Extreme Obese": "Obese Class III",
            }
        )
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 3. Core Feature Calculations (Option C Risk_Score — Display/BI/K-Means)
# ═══════════════════════════════════════════════════════════════════════════


def compute_bmi_risk_score(bmi: pd.Series) -> pd.Series:
    """
    Option C stepped cardiovascular BMI risk score (0.0 to 1.5).
    """
    bmi_f = pd.to_numeric(bmi, errors="coerce")
    return pd.Series(
        np.select(
            [
                bmi_f < 18.5,
                bmi_f < 25.0,
                bmi_f < 30.0,
                bmi_f < 35.0,
                bmi_f < 40.0,
            ],
            [0.3, 0.0, 0.3, 0.7, 1.0],
            default=1.5,
        ),
        index=bmi.index,
        dtype=float,
    )


def compute_risk_score_option_c(
    smoking: pd.Series,
    diabetic_binary: pd.Series,
    stroke: pd.Series,
    bmi_risk_score: pd.Series,
    age_numeric: pd.Series,
    physical_activity: pd.Series,
    alcohol_drinking: pd.Series,
    comorbidity_count: pd.Series,
) -> pd.Series:
    """
    Option C composite Risk_Score in [0.0, 10.0] (DISPLAY, BI, and K-MEANS ONLY):

        Risk_Score = min(10, 1.5*S + 1.5*D + 1.5*K_stroke + 1.5*B_risk
                             + 1.5*min((Age - 18) / 62, 1)
                             + 0.5*(1 - PA) + 0.5*A
                             + 1.5*min(CC / 3, 1))
    """
    age_term = ((age_numeric - 18.0) / 62.0).clip(lower=0.0, upper=1.0)
    cc_term = (comorbidity_count / 3.0).clip(lower=0.0, upper=1.0)

    raw_score = (
        1.5 * smoking
        + 1.5 * diabetic_binary
        + 1.5 * stroke
        + 1.5 * bmi_risk_score
        + 1.5 * age_term
        + 0.5 * (1.0 - physical_activity)
        + 0.5 * alcohol_drinking
        + 1.5 * cc_term
    )
    return raw_score.clip(lower=0.0, upper=10.0).round(2)


def assign_risk_tier(risk_score: pd.Series) -> pd.Series:
    """Map Option C Risk_Score [0, 10] to Low / Medium / High / Critical."""
    return pd.Series(
        np.select(
            [risk_score <= 2.5, risk_score <= 5.0, risk_score <= 7.5],
            ["Low", "Medium", "High"],
            default="Critical",
        ),
        index=risk_score.index,
        dtype=object,
    )


def _normalize_yes_no(series: pd.Series, name: str) -> pd.Series:
    """Strict Yes/No -> 1/0 conversion (case-insensitive, stripped)."""
    cleaned = series.astype(str).str.strip().str.lower()
    mapped = cleaned.map({"yes": 1, "no": 0, "1": 1, "0": 0})
    if mapped.isna().any():
        bad_vals = series[mapped.isna()].unique().tolist()
        raise ValueError(f"Unmapped binary values in '{name}': {bad_vals}")
    return mapped.astype(int)


# ═══════════════════════════════════════════════════════════════════════════
# 4. Main Feature Engineering Pipeline (Vectorized for CSV & Single Patient)
# ═══════════════════════════════════════════════════════════════════════════


def engineer_features(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Transform a raw CDC BRFSS 2020 DataFrame (17 predictors + optional target)
    into both:
      - encoded ML features (MODEL_FEATURE_COLS — no State_*, Region_*, Survey_*,
        Risk_Score, or Risk_Tier), AND
      - human-readable / BI / K-Means display columns (DISPLAY_ONLY_COLS).

    Works identically for full CSV training (319,795 rows) and single-patient
    online inference (1 row).
    """
    missing = [c for c in RAW_PREDICTOR_COLS if c not in df_raw.columns]
    if missing:
        raise ValueError(f"Missing required raw predictor column(s): {missing}")

    df = df_raw.copy()
    out = pd.DataFrame(index=df.index)

    # ── Target (optional during inference) ────────────────────────────────
    if RAW_TARGET in df.columns:
        out[RAW_TARGET] = _normalize_yes_no(df[RAW_TARGET], RAW_TARGET)

    # ── Raw numeric columns ───────────────────────────────────────────────
    out["BMI"] = pd.to_numeric(df["BMI"], errors="raise").astype(float)
    out["PhysicalHealth"] = pd.to_numeric(df["PhysicalHealth"], errors="raise").astype(float)
    out["MentalHealth"] = pd.to_numeric(df["MentalHealth"], errors="raise").astype(float)
    out["SleepTime"] = pd.to_numeric(df["SleepTime"], errors="raise").astype(float)

    # ── Binary Yes/No columns ─────────────────────────────────────────────
    for col in BINARY_YES_NO_COLS:
        out[col] = _normalize_yes_no(df[col], col)

    # ── Sex (Male=1, Female=0) ────────────────────────────────────────────
    sex_clean = df["Sex"].astype(str).str.strip().str.lower()
    sex_mapped = sex_clean.map({"male": 1, "female": 0, "1": 1, "0": 0})
    if sex_mapped.isna().any():
        raise ValueError(f"Unmapped Sex values: {df['Sex'][sex_mapped.isna()].unique().tolist()}")
    out["Sex"] = sex_mapped.astype(int)

    # ── Diabetic_Binary (Yes or Yes during pregnancy -> 1, else 0) ────────
    diab_clean = df["Diabetic"].astype(str).str.strip().str.lower()
    valid_diab = {"no", "no, borderline diabetes", "yes", "yes (during pregnancy)"}
    unknown_diab = set(diab_clean.unique()) - valid_diab
    if unknown_diab:
        raise ValueError(f"Unmapped Diabetic values: {sorted(unknown_diab)}")
    out["Diabetic_Binary"] = diab_clean.isin({"yes", "yes (during pregnancy)"}).astype(int)

    # ── GenHealth ordinal (Poor=0 .. Excellent=4) ─────────────────────────
    gh_lower_map = {k.lower(): v for k, v in GENHEALTH_MAP.items()}
    gh_mapped = df["GenHealth"].astype(str).str.strip().str.lower().map(gh_lower_map)
    if gh_mapped.isna().any():
        raise ValueError(
            f"Unmapped GenHealth values: {df['GenHealth'][gh_mapped.isna()].unique().tolist()}"
        )
    out["GenHealth"] = gh_mapped.astype(int)

    # ── Age_Numeric & Age_Group (fixed 'Elderly (70+)' label) ─────────────
    age_clean = df["AgeCategory"].astype(str).str.strip()
    age_num = age_clean.map(AGE_MIDPOINT_MAP)
    if age_num.isna().any():
        raise ValueError(
            f"Unmapped AgeCategory values: {df['AgeCategory'][age_num.isna()].unique().tolist()}"
        )
    out["Age_Numeric"] = age_num.astype(float)

    age_group_label = pd.Series(
        np.select(
            [out["Age_Numeric"] < 35, out["Age_Numeric"] < 55, out["Age_Numeric"] < 70],
            ["Young (18-34)", "Middle (35-54)", "Senior (55-69)"],
            default="Elderly (70+)",
        ),
        index=df.index,
        dtype=object,
    )
    out["Age_Group_Label"] = age_group_label
    out["Age_Group"] = age_group_label.map(AGE_GROUP_MAP).astype(int)

    # ── BMI_Category (WHO 6-class), BMI_Risk & BMI_Risk_Score ─────────────
    bmi_cat_label = pd.Series(
        np.select(
            [
                out["BMI"] < 18.5,
                out["BMI"] < 25.0,
                out["BMI"] < 30.0,
                out["BMI"] < 35.0,
                out["BMI"] < 40.0,
            ],
            [
                "Underweight",
                "Normal Weight",
                "Overweight",
                "Obese Class I",
                "Obese Class II",
            ],
            default="Obese Class III",
        ),
        index=df.index,
        dtype=object,
    )
    out["BMI_Category_Label"] = bmi_cat_label
    out["BMI_Category"] = bmi_cat_label.map(BMI_CATEGORY_MAP).astype(int)

    bmi_risk_label = bmi_cat_label.map(BMI_RISK_LABEL_MAP)
    out["BMI_Risk_Label"] = bmi_risk_label
    out["BMI_Risk"] = bmi_risk_label.map(BMI_RISK_ORDINAL_MAP).astype(int)
    out["BMI_Risk_Score"] = compute_bmi_risk_score(out["BMI"])

    # ── Comorbidity_Count (6 conditions incl. DiffWalking) & Level ────────
    cc = out[COMORBIDITY_COLS].sum(axis=1).astype(int)
    out["Comorbidity_Count"] = cc
    cc_label = pd.Series(
        np.select(
            [cc == 0, cc == 1, cc == 2],
            ["None", "Low", "Moderate"],
            default="High",
        ),
        index=df.index,
        dtype=object,
    )
    out["Comorbidity_Level_Label"] = cc_label
    out["Comorbidity_Level"] = cc_label.map(COMORBIDITY_LEVEL_MAP).astype(int)

    # ── Lifestyle_Score (0-100) & Lifestyle_Category ──────────────────────
    ls = (
        out["PhysicalActivity"] * 25
        + out["SleepTime"].between(7, 9).astype(int) * 25
        + (1 - out["Smoking"]) * 30
        + (1 - out["AlcoholDrinking"]) * 20
    ).astype(float)
    out["Lifestyle_Score"] = ls
    ls_label = pd.Series(
        np.select(
            [ls < 40, ls < 60, ls < 80],
            ["Poor", "Fair", "Good"],
            default="Excellent",
        ),
        index=df.index,
        dtype=object,
    )
    out["Lifestyle_Category_Label"] = ls_label
    out["Lifestyle_Category"] = ls_label.map(LIFESTYLE_CATEGORY_MAP).astype(int)

    # ── Health_Score [4, 26] ──────────────────────────────────────────────
    # GenHealth in {1..5} -> *4 in [4, 20]; plus inverted physical & mental (0..3 each)
    phys_inv = (1.0 - out["PhysicalHealth"] / 30.0).clip(lower=0.0, upper=1.0)
    ment_inv = (1.0 - out["MentalHealth"] / 30.0).clip(lower=0.0, upper=1.0)
    out["Health_Score"] = ((out["GenHealth"] + 1) * 4.0 + phys_inv * 3.0 + ment_inv * 3.0).round(2)

    # ── Sleep_Quality (<7 Short, 7-9 Optimal, >9 Excessive) ───────────────
    sq_label = pd.Series(
        np.select(
            [out["SleepTime"] < 7, out["SleepTime"] <= 9],
            ["Short", "Optimal"],
            default="Excessive",
        ),
        index=df.index,
        dtype=object,
    )
    out["Sleep_Quality_Label"] = sq_label
    out["Sleep_Quality"] = sq_label.map(SLEEP_QUALITY_MAP).astype(int)

    # ── Risk_Score (Option C) & Risk_Tier — DISPLAY / BI / K-MEANS ONLY ──
    out["Risk_Score"] = compute_risk_score_option_c(
        smoking=out["Smoking"],
        diabetic_binary=out["Diabetic_Binary"],
        stroke=out["Stroke"],
        bmi_risk_score=out["BMI_Risk_Score"],
        age_numeric=out["Age_Numeric"],
        physical_activity=out["PhysicalActivity"],
        alcohol_drinking=out["AlcoholDrinking"],
        comorbidity_count=out["Comorbidity_Count"],
    )
    out["Risk_Tier"] = assign_risk_tier(out["Risk_Score"])

    # ── One-Hot Encoding: Race (fixed schema, drop_first=True) ────────────
    race_clean = df["Race"].astype(str).str.strip()
    unknown_race = set(race_clean.unique()) - set(RACE_CATEGORIES)
    if unknown_race:
        raise ValueError(f"Unmapped Race values: {sorted(unknown_race)}")
    for race_val in RACE_CATEGORIES[1:]:
        out[f"Race_{race_val}"] = (race_clean == race_val).astype(int)

    # ── Clinical Interaction Terms ────────────────────────────────────────
    out["Age_BMI_Interaction"] = out["Age_Numeric"] * out["BMI"]
    out["Smoke_Diabetes"] = out["Smoking"] * out["Diabetic_Binary"]
    out["Comorbidity_Age"] = out["Comorbidity_Count"] * out["Age_Numeric"]
    out["Stroke_Kidney"] = out["Stroke"] * out["KidneyDisease"]

    return out


# ═══════════════════════════════════════════════════════════════════════════
# 5. Model Matrix & Baseline Matrix Builders
# ═══════════════════════════════════════════════════════════════════════════


def get_model_matrix(
    df_engineered: pd.DataFrame,
    feature_cols: list[str] | None = None,
) -> pd.DataFrame:
    """
    Extract ordered supervised model features and enforce guardrail assertions
    confirming no State_*, Region_*, Survey_*, Risk_Score, or Risk_Tier exist.
    """
    cols = list(MODEL_FEATURE_COLS if feature_cols is None else feature_cols)
    assert_no_forbidden_features(cols)
    missing = [c for c in cols if c not in df_engineered.columns]
    if missing:
        raise ValueError(f"Engineered DataFrame missing model feature(s): {missing}")
    return df_engineered[cols].copy()


def get_raw_baseline_matrix(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series | None]:
    """
    Build a feature matrix from the 17 RAW CDC BRFSS columns only
    (no composite scores, no engineered interactions, no State_*/Region_*/Survey_*).
    Used for the baseline Logistic Regression model.
    """
    missing = [c for c in RAW_PREDICTOR_COLS if c not in df_raw.columns]
    if missing:
        raise ValueError(f"Missing required raw predictor column(s): {missing}")

    df = df_raw.copy()
    out = pd.DataFrame(index=df.index)

    out["BMI"] = pd.to_numeric(df["BMI"], errors="raise").astype(float)
    out["PhysicalHealth"] = pd.to_numeric(df["PhysicalHealth"], errors="raise").astype(float)
    out["MentalHealth"] = pd.to_numeric(df["MentalHealth"], errors="raise").astype(float)
    out["SleepTime"] = pd.to_numeric(df["SleepTime"], errors="raise").astype(float)

    for col in BINARY_YES_NO_COLS:
        out[col] = _normalize_yes_no(df[col], col)

    sex_mapped = df["Sex"].astype(str).str.strip().str.lower().map({"male": 1, "female": 0})
    if sex_mapped.isna().any():
        raise ValueError(f"Unmapped Sex values: {df['Sex'][sex_mapped.isna()].unique().tolist()}")
    out["Sex"] = sex_mapped.astype(int)

    age_order = {k: i for i, k in enumerate(AGE_MIDPOINT_MAP.keys())}
    age_mapped = df["AgeCategory"].astype(str).str.strip().map(age_order)
    if age_mapped.isna().any():
        raise ValueError(
            f"Unmapped AgeCategory values: {df['AgeCategory'][age_mapped.isna()].unique().tolist()}"
        )
    out["Age_Ordinal_Raw"] = age_mapped.astype(int)

    gh_lower_map = {k.lower(): v for k, v in GENHEALTH_MAP.items()}
    gh_mapped = df["GenHealth"].astype(str).str.strip().str.lower().map(gh_lower_map)
    if gh_mapped.isna().any():
        raise ValueError(
            f"Unmapped GenHealth values: {df['GenHealth'][gh_mapped.isna()].unique().tolist()}"
        )
    out["GenHealth"] = gh_mapped.astype(int)

    race_clean = df["Race"].astype(str).str.strip()
    unknown_race = set(race_clean.unique()) - set(RACE_CATEGORIES)
    if unknown_race:
        raise ValueError(f"Unmapped Race values: {sorted(unknown_race)}")
    for race_val in RACE_CATEGORIES[1:]:
        out[f"Race_{race_val}"] = (race_clean == race_val).astype(int)

    diab_clean = df["Diabetic"].astype(str).str.strip()
    unknown_diab = set(diab_clean.unique()) - set(DIABETIC_RAW_CATEGORIES)
    if unknown_diab:
        raise ValueError(f"Unmapped Diabetic values: {sorted(unknown_diab)}")
    for diab_val in DIABETIC_RAW_CATEGORIES[1:]:
        out[f"Diabetic_{diab_val}"] = (diab_clean == diab_val).astype(int)

    X_raw = out[RAW_BASELINE_FEATURE_COLS].copy()
    assert_no_forbidden_features(X_raw.columns)

    y = _normalize_yes_no(df[RAW_TARGET], RAW_TARGET) if RAW_TARGET in df.columns else None
    return X_raw, y


def compute_group_ids(df_raw: pd.DataFrame) -> np.ndarray:
    """
    Assign a deterministic integer group ID to every unique combination of the
    17 raw predictor columns. Used with StratifiedGroupKFold so duplicate
    predictor profiles never span train/validation/test boundaries.
    """
    missing = [c for c in RAW_PREDICTOR_COLS if c not in df_raw.columns]
    if missing:
        raise ValueError(f"Missing required raw predictor column(s): {missing}")
    group_ids, _ = pd.factorize(
        pd.util.hash_pandas_object(df_raw[RAW_PREDICTOR_COLS], index=False),
        sort=True,
    )
    return group_ids.astype(np.int64)


# ═══════════════════════════════════════════════════════════════════════════
# 6. Single-Patient Adapter (FastAPI & Streamlit)
# ═══════════════════════════════════════════════════════════════════════════


def patient_dict_to_dataframe(patient_data: dict) -> pd.DataFrame:
    """
    Convert a single patient dictionary (either FastAPI snake_case keys or
    BRFSS/Streamlit PascalCase keys) into a 1-row raw DataFrame accepted by
    engineer_features().
    """
    normalized: dict[str, object] = {}
    for k, v in patient_data.items():
        target_key = SNAKE_TO_PASCAL_MAP.get(k, k)
        if target_key in RAW_PREDICTOR_COLS or target_key == RAW_TARGET:
            normalized[target_key] = v

    missing = [c for c in RAW_PREDICTOR_COLS if c not in normalized]
    if missing:
        raise ValueError(f"Patient payload missing required field(s): {missing}")

    return pd.DataFrame([normalized], columns=RAW_PREDICTOR_COLS)
