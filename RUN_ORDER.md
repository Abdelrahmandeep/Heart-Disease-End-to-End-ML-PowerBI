# RUN_ORDER.md — Reproducible Execution Guide

**`Machine Learning/heart_disease_project.ipynb`** is **completely self-contained** for training, splitting, evaluation, calibration, K-Means, XAI, figures, and backend artifact export. It depends on only **one** external project file: **`features.py`** (shared with FastAPI and Streamlit).

You can empty `Machine Learning/outputs/` before starting — everything is rebuilt cleanly from **`Machine Learning/data/heart_2020_cleaned.csv`**.

---

## Step 0 — Environment Setup (Once)

Run in PowerShell from the project root (`c:\Users\hp\OneDrive\Desktop\Heart re`):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r "Machine Learning\requirements.txt"
pip install ipykernel jupyter
python -m ipykernel install --user --name=heart-py312 --display-name="Python 3.12 (.venv)"
```

Select kernel **`Python 3.12 (.venv)`** in VS Code / Jupyter.

*(Optional clean start: empty `Machine Learning\outputs\` before Step 1. You do **not** need to run `Feature_Engineering_Heart_Disease.ipynb` — it is now an optional EDA/inspection notebook only.)*

---

## Step 1 — Run `heart_disease_project.ipynb` in Smoke-Test Mode (`QUICK = True`)

**Cell 1 settings:**
- `QUICK = True`
- `RUN_FINAL_TEST = False`
- `SYNC_TO_BACKEND = False`
- `FORCE_RETRAIN = False`
- `SEED = 42`
- `MODES = ["primary", "sensitivity"]`

**Action:** Run All Cells top to bottom to verify there are zero errors and check the printed step timings.

**Outputs:** Isolated folder `Machine Learning/outputs/verified_quick/`.

**Estimated duration:** ~`1 – 2 minutes`.

---

## Step 2 — Run `heart_disease_project.ipynb` Full Training (`QUICK = False`, Test LOCKED)

**Cell 1 settings:**
- `QUICK = False`
- `RUN_FINAL_TEST = False`
- `SYNC_TO_BACKEND = False`
- `FORCE_RETRAIN = False`
- `SEED = 42`
- `MODES = ["primary", "sensitivity"]`
- `OVERRIDE_N_TRIALS = None` *(LR=12, RF=20, XGB=25, LGBM=25, MLP=15)*

**Action:** Run All Cells top to bottom.
- **Safe resume:** If interrupted, re-run with the **exact same code & settings** — `run_signature.json` hashes `features.py`, all method code cells (excluding Cell 1 toggles), and settings, so Optuna resumes from SQLite and completed models load from checkpoints. Editing any method cell or `features.py` clears stale outputs automatically.

**Outputs in `Machine Learning/outputs/verified/`:**
- `run_signature.json`
- `phase2_data_report.json` & `phase2_feature_schema.csv`
- `splits/{primary,sensitivity}_split_indices.npz` & `_split_summary.json`
- `optuna/primary_*.db`
- `models/{primary,sensitivity}_*.pkl` & `*_val_metrics.json`
- `primary_bmi_ablation_val.csv` & `.json`
- `primary_smote_vs_class_weight_cv.csv`
- `primary_validation_leaderboard.csv` & `sensitivity_validation_leaderboard.csv`
- `artifacts/{primary,sensitivity}/`:
  - `winning_model.pkl`, `winner_scaler.pkl`, `winner_feature_names.pkl`, `winner_num_cols.pkl`
  - `calibrator.pkl` *(only if sigmoid/isotonic beat `none` on val OOF Brier)*
  - `kmeans_model.pkl`, `kmeans_scaler.pkl`, `kmeans_metadata.json`
  - `winning_config.json`

**Measured duration:** about **18 minutes**.

---

## Step 3 — ONE Final Held-Out Test Pass + XAI + Backend Sync

After inspecting Step 2's validation leaderboard, BMI ablation, calibration choice, and threshold:

**Cell 1 settings:**
- `QUICK = False`
- `RUN_FINAL_TEST = True`
- `SYNC_TO_BACKEND = True`
- `FORCE_RETRAIN = False` *(Cell 1 toggles are excluded from the resume hash, so Step 2 models are preserved and NOT retrained!)*

**Action:** Run All Cells (or Cells 1–26 + 27–28).

**Additional outputs in `Machine Learning/outputs/verified/`:**
- **`final_verified_metrics.json`** *(single source of truth for paper & apps)*
- `{primary,sensitivity}_final_model_comparison.csv`
- `{primary,sensitivity}_final_bootstrap_cis.csv`
- `{primary,sensitivity}_final_roc_curves.csv`
- `{primary,sensitivity}_final_pr_curve.csv`
- `{primary,sensitivity}_final_calibration_curve.csv`
- `{primary,sensitivity}_final_kmeans_profiles.csv`
- `primary_feature_importance_final.csv`
- `primary_final_pdp_data.csv`
- `primary_final_learning_curve.csv`
- `figures/primary/*.png` *(ROC, PR, CM, calibration, comparison, SHAP bar/beeswarm, PDP, learning curve)* + `figures/sensitivity/*.png`
- Synced pure-library bundle copied to **`backend/app/ml/`**

**Measured duration:** about **6 minutes**.

---

## Step 4 — Required After Any Run With `SYNC_TO_BACKEND = True`: Relabel K-Means Segments & Restart Apps

Run this command from the project root (`c:\Users\hp\OneDrive\Desktop\Heart re`) with `.venv` active immediately after any run that syncs artifacts to `backend/app/ml/`:

```powershell
python "Machine Learning\relabel_segments.py"
```

This relabels the K-Means clusters by observed **training** heart disease rate (without refitting or reading test rows) in both `Machine Learning/outputs/verified/` and `backend/app/ml/`.

After it completes, **restart the apps** (FastAPI / Docker backend and Streamlit) so they reload the updated `kmeans_metadata.json`.

---

## Step 5 — Optional Verification (Apps & Tests)

```powershell
# Streamlit app (reads outputs/verified/artifacts/primary/)
streamlit run "Machine Learning\app.py"

# Backend ML smoke script (reads backend/app/ml/)
python "backend\test_ml_service.py"

# Backend pytest suite (if backend deps installed or inside Docker)
cd backend
pytest -v

# Docker rebuild (Python 3.12 + shared root features.py)
docker compose build backend
docker compose up -d
```

---

## Optional Notebook

- **`Machine Learning/Feature_Engineering_Heart_Disease.ipynb`**: No longer required for training. Use only if you want to browse raw data, duplicate counts, engineered `features.py` outputs, or run the opt-in synthetic Power BI CSV export (`EXPORT_POWERBI_ENRICHED = True`).
