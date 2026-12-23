# Heart Disease Status Classification & Analytics Platform

End-to-end graduation project classifying **current self-reported** heart disease status (not future disease incidence) from the 2020 CDC BRFSS *Personal Key Indicators of Heart Disease* CSV (`heart_2020_cleaned.csv`). The repository combines a reproducible machine learning notebook, a shared feature module (`features.py`), a bilingual (English / Arabic RTL) FastAPI + Next.js web application backed by PostgreSQL, a Streamlit dashboard, Power BI assets, and a legacy SQL Server BI pipeline.

> **Author:** Abdelrahman Elnaggar  
> **Teaching Assistant:** Mohamed Shaaban  
> **Institution:** Egyptian Institute of Alexandria Academy for Management and Accounting, Alexandria, Egypt

---

## Verified Model Results

All numbers below come directly from [`Machine Learning/outputs/verified/final_verified_metrics.json`](Machine%20Learning/outputs/verified/final_verified_metrics.json) (seed `42`, `30` engineered features excluding BMI terms, `1,000` stratified bootstrap resamples).

- **Selected model:** `LightGBM` (`class_weight`, `n_estimators = 600`, `num_leaves = 15`, `learning_rate = 0.0137`, `min_child_samples = 34`, `subsample = 0.6011`, `colsample_bytree = 0.8472`, `reg_alpha = 0.0650`, `reg_lambda = 0.0473`)
- **Calibration:** `isotonic` regression (method chosen by group-aware out-of-fold Brier score on validation; final calibrator fitted on the whole validation set)
- **Baseline comparison:** A logistic regression on raw columns reached test ROC-AUC `0.8408` vs `0.8439` for LightGBM (both uncalibrated).

### Held-Out Test Performance

| Run | Test *n* (Pos.) | Threshold (τ) | ROC-AUC (95% CI) | PR-AUC (95% CI) | Brier (95% CI) | Recall (95% CI) | Specificity (95% CI) | Precision (95% CI) | F1 (95% CI) | Accuracy (95% CI) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Primary, calibrated @ Youden** | 47,967 (4,104; 8.56%) | 0.0933 | **0.8437** (0.8381–0.8494) | 0.3395 (0.3274–0.3519) | 0.0653 (0.0646–0.0660) | 0.8170 (0.8053–0.8285) | 0.7164 (0.7121–0.7208) | 0.2123 (0.2091–0.2159) | 0.3371 (0.3324–0.3423) | 0.7250 (0.7212–0.7291) |
| Primary, calibrated @ 0.50 | 47,967 (4,104; 8.56%) | 0.5000 | 0.8437 (0.8381–0.8494) | 0.3395 (0.3274–0.3519) | 0.0653 (0.0646–0.0660) | 0.0816 (0.0731–0.0899) | 0.9939 (0.9931–0.9946) | 0.5574 (0.5212–0.5959) | 0.1424 (0.1286–0.1559) | 0.9159 (0.9150–0.9168) |
| Primary, uncalibrated @ 0.50 | 47,967 (4,104; 8.56%) | 0.5000 | 0.8439 | 0.3505 | 0.1691 | 0.8099 | 0.7243 | 0.2156 | 0.3406 | 0.7317 |
| **Sensitivity (deduplicated), calibrated @ Youden** | 45,255 (4,089; 9.04%) | 0.0748 | **0.8380** (0.8321–0.8435) | 0.3447 (0.3314–0.3570) | 0.0687 (0.0681–0.0695) | 0.8173 (0.8051–0.8288) | 0.7071 (0.7028–0.7116) | 0.2170 (0.2136–0.2203) | 0.3430 (0.3378–0.3477) | 0.7171 (0.7131–0.7213) |

- **Primary calibrated confusion matrix (τ = 0.0933):** `TN = 31,425`, `FP = 12,438`, `FN = 751`, `TP = 3,353`
- **Sensitivity calibrated confusion matrix (τ = 0.0748):** `TN = 29,110`, `FP = 12,056`, `FN = 747`, `TP = 3,342`

### Primary Held-Out Test Segments (Train-Only K-Means, Relabeled by Observed Train Rate)

| Label | Test *n* (Share) | Mean Calibrated Prob. | Observed HD Rate | Mean `Risk_Score` |
| :--- | :---: | :---: | :---: | :---: |
| Low Risk | 12,345 (25.74%) | 0.75% | 0.71% | 1.114 |
| Average Risk A | 5,747 (11.98%) | 5.41% | 5.69% | 3.628 |
| Average Risk B | 14,329 (29.87%) | 7.67% | 7.46% | 2.309 |
| Average Risk C | 8,885 (18.52%) | 8.27% | 8.55% | 3.275 |
| High Risk | 6,661 (13.89%) | 28.19% | 27.92% | 5.557 |

*(Top SHAP features on the final LightGBM model: `Age_Numeric` `0.7236`, `Comorbidity_Age` `0.3949`, `Health_Score` `0.3433`, `Sex` `0.3117`, `GenHealth` `0.1314`. Note: `Risk_Score` is used for display, BI, and clustering only — never as a supervised model input.)*

---

## Project Structure

```text
Heart re/
├── README.md                                  # Project overview (this file)
├── RUN_ORDER.md                               # Step-by-step reproducible execution guide
├── features.py                                # Single shared feature module (notebook, FastAPI, Streamlit)
├── docker-compose.yml                         # PostgreSQL + FastAPI backend + Next.js frontend
├── .dockerignore
├── .env.example
├── Research_Paper_Heart_Disease.pdf           # Final exported research paper
├── Research_Paper_Heart_Disease.md            # Editable Markdown paper source
├── Research_Paper_Heart_Disease_IJACSA.html   # Print-ready two-column HTML paper source
│
├── Machine Learning/
│   ├── heart_disease_project.ipynb            # Self-contained training, evaluation, XAI & export notebook
│   ├── Feature_Engineering_Heart_Disease.ipynb # Optional EDA / inspection notebook
│   ├── relabel_segments.py                    # Standalone train-only K-Means relabeling script
│   ├── export_powerbi_enriched.py             # Opt-in synthetic BI enrichment exporter (never read by ML)
│   ├── redraw_confusion_matrix.py             # Standalone Figure 3 plotting utility
│   ├── app.py                                 # Streamlit interactive app
│   ├── requirements.txt                       # Pinned Python 3.12 ML dependencies
│   ├── data/                                  # Raw CSV (training source) & reference Excel workbooks
│   └── outputs/verified/                      # Verified models, splits, metrics, CSVs, and figures
│
├── backend/                                   # FastAPI service (loads synced artifacts from backend/app/ml/)
│   ├── app/ml/                                # Synced pure-library model, calibrator, scaler, K-Means & metadata
│   ├── tests/                                 # Pytest suite
│   ├── test_ml_service.py                     # Standalone ML service smoke check
│   ├── Dockerfile                             # Python 3.12 image bundling shared features.py
│   └── requirements.txt
│
├── frontend/                                  # Next.js bilingual (EN / AR RTL) web interface
├── database/                                  # PostgreSQL schema (init.sql) & seed script
├── power bi/                                  # Power BI dashboard (.pbix)
├── assets/screenshots/                        # Saved UI/dashboard screenshots
│
├── sql/                                       # [Legacy BI] SQL Server Medallion scripts & HeartDiseaseDB.bak
└── etl/                                       # [Legacy BI] Python ETL scripts for SQL Server Medallion layer
```

> **Legacy BI component:** `sql/` (including `HeartDiseaseDB.bak` and `SQL Analysis.sql`) and `etl/` belong to the earlier SQL Server Medallion BI pipeline. They are **not** used by the current FastAPI/PostgreSQL app, Docker Compose stack, or machine learning notebook, and synthetic geographic/date fields are strictly excluded from supervised model training.

---

## Current Workflow

For full instructions, flags, and safe-resume details, follow [`RUN_ORDER.md`](RUN_ORDER.md).

1. **Create the Python 3.12 environment** and install `Machine Learning/requirements.txt`:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r "Machine Learning\requirements.txt"
   ```
2. **Run [`Machine Learning/heart_disease_project.ipynb`](Machine%20Learning/heart_disease_project.ipynb)** — it handles group-aware splitting, BMI ablation, Optuna tuning, in-fold SMOTE vs. class-weighting comparison, validation model selection, isotonic calibration, threshold selection, train-only K-Means clustering, locked test evaluation, SHAP/PDP/learning-curve analysis, and syncing artifacts to `backend/app/ml/`.
   - Use `QUICK = True` for a fast smoke test (writes to `outputs/verified_quick/`).
   - Use `QUICK = False`, `RUN_FINAL_TEST = False` for full training with the test set locked.
   - Set `RUN_FINAL_TEST = True`, `SYNC_TO_BACKEND = True` once to evaluate the held-out test set and sync `backend/app/ml/`.
3. **Required after every run with `SYNC_TO_BACKEND = True`:** relabel K-Means segments from observed training prevalence, then restart the apps (FastAPI / Docker backend and Streamlit):
   ```powershell
   python "Machine Learning\relabel_segments.py"
   ```
4. **Optional standalone utilities** (neither modifies the notebook or retrains models):
   - Redraw Figure 3 with centered unclipped title: `python "Machine Learning\redraw_confusion_matrix.py" --mode primary`
   - Export optional synthetic Power BI dataset: `python "Machine Learning\export_powerbi_enriched.py"`
5. **Run the applications:**
   - **Streamlit:** `streamlit run "Machine Learning\app.py"`
   - **Docker full stack (PostgreSQL + FastAPI + Next.js):** `docker compose up --build`
   - **Backend ML smoke check:** `python "backend\test_ml_service.py"`

---

## Disclaimer

This project is an academic classification study on self-reported survey data. It is **not** a clinical diagnostic tool and does not predict future cardiovascular events.
