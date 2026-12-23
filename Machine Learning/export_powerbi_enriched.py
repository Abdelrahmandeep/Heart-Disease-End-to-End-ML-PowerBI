#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
export_powerbi_enriched.py — Power BI / Star Schema Enrichment ONLY
===================================================================
Creates a Power BI-ready dataset from the raw CSV using the shared
features.py definitions (Option C Risk_Score, fixed Age_Group, WHO 6-class
BMI_Category, Health_Score [4,26], Lifestyle_Score [0,100], Comorbidity_Count).

SYNTHETIC ENRICHMENT WARNING:
  Because the public CDC BRFSS 2020 CSV omits US state identifiers and
  granular survey dates, State_*, Region_*, and Survey_* columns added here
  are SYNTHETICALLY ASSIGNED solely for Power BI Star Schema / dashboard
  demonstration.

  *** THESE COLUMNS ARE STRICTLY FORBIDDEN IN ML TRAINING. ***
  heart_disease_project.ipynb reads heart_2020_cleaned.csv directly and never reads
  outputs from this script.

Run manually only (after Phase 1–5 training if you want updated ML predictions
joined later):
    python "Machine Learning/export_powerbi_enriched.py"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import features as feat  # noqa: E402

DATA_CSV_PATH = SCRIPT_DIR / "data" / "heart_2020_cleaned.csv"
LEGACY_XLSX_PATH = SCRIPT_DIR / "data" / "heart_disease_project_full.xlsx"
OUTPUT_DIR = SCRIPT_DIR / "outputs" / "powerbi"
RANDOM_STATE = 42


def load_dim_states_reference(xlsx_path: Path) -> pd.DataFrame:
    """
    Read-only load of the 50-state lookup table ('dim_States' sheet) from
    heart_disease_project_full.xlsx. Used ONLY for Power BI geographic demos.
    """
    if not xlsx_path.exists():
        raise FileNotFoundError(
            f"State reference workbook not found: {xlsx_path}. "
            "Required solely for Power BI geographic enrichment."
        )
    dim_states = pd.read_excel(xlsx_path, sheet_name="dim_States")
    expected = {
        "State",
        "State_Code",
        "Region",
        "Population_M",
        "HD_Prevalence_Pct",
        "Obesity_Rate_Pct",
        "Smoking_Rate_Pct",
        "Uninsured_Rate_Pct",
        "Median_Income_K",
        "Health_Rank_2020",
        "Health_Tier",
        "HD_vs_National",
        "HD_Risk_Label",
    }
    missing = expected - set(dim_states.columns)
    if missing:
        raise ValueError(f"dim_States sheet missing expected columns: {sorted(missing)}")
    return dim_states


def add_synthetic_bi_dimensions(
    df_bi: pd.DataFrame,
    dim_states: pd.DataFrame,
    seed: int = RANDOM_STATE,
) -> pd.DataFrame:
    """
    Attach synthetic Survey_* time columns (2018-2022) and population-weighted
    State_*/Region_* columns for Power BI demonstration ONLY.
    """
    rng = np.random.default_rng(seed)
    n = len(df_bi)
    out = df_bi.copy()

    # Synthetic Survey_* temporal dimension (Power BI Time Intelligence only)
    years = rng.choice([2018, 2019, 2020, 2021, 2022], size=n, p=[0.15, 0.18, 0.22, 0.25, 0.20])
    quarters = rng.integers(1, 5, size=n)
    month_offset = rng.integers(0, 3, size=n)
    months = (quarters - 1) * 3 + 1 + month_offset
    out["Survey_Year"] = years
    out["Survey_Quarter"] = quarters
    out["Survey_Month"] = months
    out["Synthetic_Time_Flag"] = 1

    # Synthetic population-weighted US State assignment (Power BI map visual only)
    pops = dim_states["Population_M"].to_numpy(dtype=float)
    probs = pops / pops.sum()
    state_idx = rng.choice(len(dim_states), size=n, p=probs)
    picked = dim_states.iloc[state_idx].reset_index(drop=True)

    out["State"] = picked["State"].values
    out["State_Code"] = picked["State_Code"].values
    out["Region"] = picked["Region"].values
    out["State_HD_Prevalence"] = picked["HD_Prevalence_Pct"].values
    out["State_Obesity_Rate"] = picked["Obesity_Rate_Pct"].values
    out["State_Smoking_Rate"] = picked["Smoking_Rate_Pct"].values
    out["State_Uninsured_Rate"] = picked["Uninsured_Rate_Pct"].values
    out["State_Median_Income_K"] = picked["Median_Income_K"].values
    out["State_Health_Rank"] = picked["Health_Rank_2020"].values
    out["State_Health_Tier"] = picked["Health_Tier"].values
    out["State_HD_vs_National"] = picked["HD_vs_National"].values
    out["State_Risk_Label"] = picked["HD_Risk_Label"].values
    out["State_Population_M"] = picked["Population_M"].values
    out["Synthetic_Geo_Flag"] = 1
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export Power BI-only enriched dataset (includes synthetic State_*/Region_*/Survey_*)."
    )
    parser.add_argument("--csv", type=Path, default=DATA_CSV_PATH)
    parser.add_argument("--states-xlsx", type=Path, default=LEGACY_XLSX_PATH)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--seed", type=int, default=RANDOM_STATE)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    df_raw = pd.read_csv(args.csv)
    df_eng = feat.engineer_features(df_raw[feat.RAW_ALL_COLS])

    # Build clean human-readable BI table using canonical features.py outputs
    df_bi = pd.DataFrame(index=df_raw.index)
    df_bi["PatientID"] = [f"P{i + 1:06d}" for i in range(len(df_raw))]
    for col in feat.RAW_ALL_COLS:
        df_bi[col] = df_raw[col].values

    df_bi["HeartDisease_Binary"] = df_eng["HeartDisease"].values
    df_bi["Age_Numeric"] = df_eng["Age_Numeric"].values
    df_bi["Age_Group"] = df_eng["Age_Group_Label"].values
    df_bi["BMI_Category"] = df_eng["BMI_Category_Label"].values
    df_bi["BMI_Risk"] = df_eng["BMI_Risk_Label"].values
    df_bi["BMI_Risk_Score"] = df_eng["BMI_Risk_Score"].values
    df_bi["Diabetic_Binary"] = df_eng["Diabetic_Binary"].map({1: "Yes", 0: "No"}).values
    df_bi["Comorbidity_Count"] = df_eng["Comorbidity_Count"].values
    df_bi["Comorbidity_Level"] = df_eng["Comorbidity_Level_Label"].values
    df_bi["Risk_Score"] = df_eng["Risk_Score"].values
    df_bi["Risk_Tier"] = df_eng["Risk_Tier"].values
    df_bi["Lifestyle_Score"] = df_eng["Lifestyle_Score"].values
    df_bi["Lifestyle_Category"] = df_eng["Lifestyle_Category_Label"].values
    df_bi["Health_Score"] = df_eng["Health_Score"].values
    df_bi["Sleep_Quality"] = df_eng["Sleep_Quality_Label"].values
    df_bi["Is_Exact_Dup_18Cols"] = df_raw.duplicated(subset=feat.RAW_ALL_COLS, keep="first").astype(int).values

    dim_states = load_dim_states_reference(args.states_xlsx)
    df_bi = add_synthetic_bi_dimensions(df_bi, dim_states, seed=args.seed)

    out_csv = args.output_dir / "heart_disease_powerbi_enriched.csv"
    df_bi.to_csv(out_csv, index=False)
    print(f"Saved Power BI-only enriched dataset ({len(df_bi):,} rows x {df_bi.shape[1]} cols) -> {out_csv}")
    print("NOTE: Contains synthetic State_*, Region_*, and Survey_* columns. NEVER use for ML training.")


if __name__ == "__main__":
    main()
