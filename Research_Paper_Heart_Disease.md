# Classification of Self-Reported Heart Disease Status from CDC BRFSS 2020 Survey Data: A Leakage-Controlled, Calibrated, and Interpretable Study

**Abdelrahman Elnaggar**  
Teaching Assistant: Mohamed Shaaban  
Egyptian Institute of Alexandria Academy for Management and Accounting, Alexandria, Egypt  
December 2026

---

## Abstract

Population health surveys offer a low-cost way to study who reports heart disease, but machine learning results on these datasets are easy to overstate through duplicate-profile leakage, uncalibrated probabilities, and test-set threshold tuning. We compared seven classifiers for cross-sectional classification of *current self-reported* heart disease status (not future disease incidence) in the 2020 CDC Behavioral Risk Factor Surveillance System (BRFSS) extract (`N = 319,795`; `8.56%` positive). Identical 17-predictor profiles were grouped before creating a stratified `70/15/15` train/validation/test split (`223,861 / 47,967 / 47,967`), and feature selection, model choice, calibration, and threshold selection used training and validation data only. An exact-deduplicated dataset (`N = 301,717`; `9.04%` positive) was run as a sensitivity check. A 30-feature matrix without BMI terms matched a 34-feature set within `0.0003` validation ROC-AUC and was kept for simplicity. Across all five tuned model families, class weighting (or unweighted training for the MLP) outperformed SMOTE applied inside training folds. Under a pre-specified `0.002` validation ROC-AUC parsimony rule, class-weighted LightGBM with isotonic calibration reached a held-out test ROC-AUC of `0.8437` (95% CI `0.8381–0.8494`), PR-AUC of `0.3395` (`0.3274–0.3519`), and Brier score of `0.0653` (`0.0646–0.0660`, down from `0.1691` uncalibrated). At the validation-selected Youden threshold (`τ = 0.0933`), test recall was `0.8170` (`0.8053–0.8285`), specificity `0.7164` (`0.7121–0.7208`), precision `0.2123` (`0.2091–0.2159`), and F1 `0.3371` (`0.3324–0.3423`). In the deduplicated sensitivity run (`n = 45,255` test), ROC-AUC was `0.8380` (`0.8321–0.8435`) and Brier score `0.0687`. A logistic regression on raw survey columns performed nearly as well (`0.8408` uncalibrated test ROC-AUC vs. `0.8439`). SHAP values pointed to age, age-by-comorbidity interaction, self-rated health score, sex, and general health rating as the main inputs. Train-only K-Means clustering (`k = 5`), relabeled by observed training prevalence, separated test respondents from `0.71%` to `27.92%` observed heart disease prevalence.

**Keywords:** heart disease classification; BRFSS 2020; LightGBM; probability calibration; group-aware splitting; data leakage; Optuna; SHAP; K-Means clustering.

---

## I. Introduction

Cardiovascular diseases caused an estimated 19.8 million deaths in 2022, roughly 32% of all deaths worldwide [1]. Confirming coronary heart disease requires clinical examination and diagnostic tests that cannot be run routinely across entire populations. Large telephone surveys such as the U.S. Centers for Disease Control and Prevention (CDC) Behavioral Risk Factor Surveillance System (BRFSS) [2] collect demographics, habits, and self-reported medical history from hundreds of thousands of adults, making it possible to measure how well non-clinical answers separate people who report heart disease from those who do not.

The target variable should be described accurately. The BRFSS `HeartDisease` column asks whether a respondent has *ever* been told they had coronary heart disease or a myocardial infarction. It records *existing, self-reported status* at the interview date rather than new events observed over time. Any model trained on it classifies current status; it cannot predict who will develop heart disease in the future.

Four recurring problems can make survey-based classification results look stronger or more useful than they are:

1. **Duplicate-profile leakage.** The cleaned 2020 BRFSS file contains `18,078` exact duplicate rows and `1,136` distinct 17-predictor profiles that carry both `Yes` and `No` outcomes. A random split places identical profiles in both training and test sets.
2. **Selection and threshold leakage.** Picking a model or optimizing Youden's *J* cutoff on the test set inflates reported scores, and applying a default `0.50` cutoff at `8.56%` prevalence hides the real trade-off between recall and precision.
3. **Uncalibrated scores.** Class weighting improves minority recall at `0.50` by shifting log-odds upward, so raw outputs cannot be read as probabilities until they are recalibrated.
4. **Mismatched explanations and cluster names.** Some pipelines explain a substitute model instead of the final classifier, or label clusters with hand-weighted risk scores that disagree with actual disease rates.

This paper addresses all four points in one reproducible pipeline built only from the raw 2020 BRFSS CSV. We group identical 17-predictor profiles before making a stratified `70/15/15` split, repeat the workflow on the exact-deduplicated dataset (`301,717` rows) as a sensitivity check, keep synthetic geographic/date reporting columns and hand-weighted risk scores out of supervised training, compare seven classifiers including a raw-column baseline using Optuna and in-fold SMOTE versus class weighting, select model, calibration, and threshold on validation only, compute 1,000-resample bootstrap 95% confidence intervals, generate SHAP, partial dependence, and learning-curve diagnostics on the chosen model alone, and fit train-only K-Means clusters (`k = 5`) named by observed training prevalence.

---

## II. Related Work

Published heart disease classification studies differ widely in data source, duplicate handling, class-imbalance treatment, test prevalence, and reporting choices, so headline figures are not directly comparable. Table I summarizes six peer-reviewed studies alongside the present work.

**Table I. Summary of Prior Peer-Reviewed Studies and This Work**

| Study | Venue & Link / DOI | Dataset & Size | Preprocessing / Imbalance | Primary Model(s) | Reported Metrics | Calibration / Group Split / XAI |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Moore & Bell (2022) [3] | *Clin. Med. Insights Cardiol.*, 16 · `10.1177/11795468221133611` | UK Biobank prospective (>500k; incident MI) | Prospective cohort; 90/10 split | XGBoost vs. LR | ROC-AUC: `0.86` (XGB) vs. `0.77` (LR) | Clinical markers; SHAP; not BRFSS |
| Deng, Lu & Hu (2025) [4] | *PLOS ONE*, e0330377 · `10.1371/journal.pone.0330377` | BRFSS 2015 (`n = 253,680`; `23,893` CHD+) | Default/tuned boosting | LightGBM | Acc. `90.60%`; AUROC `0.8106` / `0.8111` | LightGBM + SHAP; earlier 2015 survey |
| Sultan et al. (2025) [5] | *Symmetry*, 17(2):185 · `10.3390/sym17020185` | BRFSS 2020 (`n = 319,795`, 18 cols) | SMOTE / Borderline-SMOTE | Stacking (NB, CatBoost, DT → GB) | Acc., F1, Prec., Rec. ≈ `0.91` | SHAP |
| Chen et al. (2026) [6] | *Front. Mol. Biosci.*, 12:1763157 · `10.3389/fmolb.2025.1763157` | BRFSS 2020 (`n = 319,795`, 17 pred.) | Borderline-SMOTE on training; 2-layer stacking | NB, DT, CatBoost, GBT stacking | Acc. `86.69%`; weighted F1 `86.91%` | SHAP |
| Imani et al. (2026) [7] | *Am. Heart J. Plus*, 63:100719 · `10.1016/j.ahjo.2026.100719` | BRFSS 2022 (`n = 221,643`, 13 pred.) | SMOTE + 10-fold CV | XGBoost (vs. RF, LR, NB) | Acc. `94.2%`; F1 `85.3%`; ROC-AUC `0.94` | SHAP + BMI notes |
| Tangprasert et al. (2026) [8] | *IJACSA*, 17(8):126–134 · [IJACSA PDF](https://thesai.org/Downloads/Volume17No8/Paper_13-Explainable_Machine_Learning_for_Cardiovascular_Disease_Prediction.pdf) | BRFSS 2020 deduped (`n = 301,717`, 17 pred.) | Exact-row filter; cost-sensitive; 80/20 split | Tuned XGBoost (6 families) | F1 `0.3939` (`0.384–0.403`); ROC-AUC `0.8362` (`0.829–0.843`); AP `0.3472` | Cross-sectional framing & SHAP; no calibration, no group split, no clustering |
| **This Study (2026)** | Present work | BRFSS 2020 (`319,795` primary; `301,717` sens.) | Group-aware 70/15/15; in-fold SMOTE vs. CW; Optuna; BMI ablation | Tuned LightGBM + isotonic (7 models) | **Primary test:** ROC-AUC `0.8437` (`0.8381–0.8494`); PR-AUC `0.3395`; Brier `0.0653`; Rec. `0.8170` | Group split, isotonic calibration, bootstrap CIs, final-model SHAP/PDP/LC, train-only K-Means |

Because datasets, class-imbalance treatments, evaluation splits, and reported averaging schemes differ across these studies, their headline accuracy and F1 figures are not directly comparable [4]–[7]. The closest study to ours is Tangprasert et al. [8], which removes exact duplicate rows, uses cost-sensitive weights instead of synthetic oversampling, frames the task as classification of existing status, and reports approximate confidence intervals. It does not check probability calibration, isolate conflicting-label predictor profiles across splits, or perform respondent segmentation. Prospective clinical work such as Moore and Bell [3] shows why telephone-survey classifiers should not be conflated with longitudinal incident-disease models.

---

## III. Methods

### A. Data and Duplicate Audit

All modeling reads directly from the cleaned 2020 CDC BRFSS *Personal Key Indicators of Heart Disease* CSV (`319,795` rows, `18` columns, no missing values) [2], [9]. The binary outcome `HeartDisease` marks whether a respondent reported ever being diagnosed with coronary heart disease or myocardial infarction (`27,373` `Yes`, `8.56%`; `292,422` `No`, `91.44%`; negative-to-positive ratio `10.68:1`).

Because the file has no respondent ID, identical rows may be repeated entries or different people giving identical answers. Across all 18 columns, there are `18,078` extra exact duplicate rows (`29,930` rows involved overall). The positive rate inside those extra duplicate rows is only `0.62%`—well below the `8.56%` overall rate—because younger, healthier profiles repeat most often. Removing exact duplicates leaves `301,717` rows (`27,261` `Yes`, `9.04%`; ratio `10.07:1`). Across the 17 predictors alone, there are `300,581` unique profiles (`12,512` multi-row groups in the primary data, max size `17`), including `1,136` conflicting-label groups (`3,178` rows) carrying both `Yes` and `No` targets.

Our **primary analysis** keeps all `319,795` rows so the raw prevalence stays intact, while locking identical 17-predictor profiles inside the same split and CV fold. Our **sensitivity analysis** repeats the same workflow on the `301,717` exact-deduplicated rows, still grouped on the 17 predictors.

### B. Group-Aware 70/15/15 Split

Every unique combination of the 17 raw predictors received a deterministic integer group ID and was placed into one of `20` stratified folds (`seed = 42`): folds `0–13` for training (`70%`), `14–16` for validation (`15%`), and `17–19` for testing (`15%`). To avoid slow per-group Python loops over `300,581` groups, fold placement aggregated per-group `(size, positives, negatives)` with vectorized counts, placed multi-row groups largest-first by incremental squared-error balance, and distributed singletons per class round-robin. Assertions checked exact row partitioning, zero group overlap across every pair of splits, split shares within `±1.5%` of `70/15/15`, and class-rate deviation within `±0.5` percentage points (Table II). The test set stayed locked behind a flag until the single final evaluation.

**Table II. Stratified Group-Aware 70/15/15 Split Summary (`seed = 42`)**

| Analysis Mode | Split | Rows ($n$) | Share (%) | Unique 17-Pred. Groups | Positive ($n$) | Positive Rate (%) | Diff vs. Full (pp) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Primary (`319,795`) | Train | 223,861 | 70.00 | 210,407 | 19,165 | 8.561 | +0.002 |
| Primary | Validation | 47,967 | 15.00 | 45,087 | 4,104 | 8.556 | −0.004 |
| Primary | Test | 47,967 | 15.00 | 45,087 | 4,104 | 8.556 | −0.004 |
| Sensitivity (`301,717`) | Train | 211,205 | 70.00 | 210,407 | 19,083 | 9.035 | 0.000 |
| Sensitivity | Validation | 45,257 | 15.00 | 45,087 | 4,089 | 9.035 | −0.000 |
| Sensitivity | Test | 45,255 | 15.00 | 45,087 | 4,089 | 9.036 | +0.000 |

### C. Features and Strict Role Separation

One shared Python module produces identical features for training and inference and raises an error on any unmapped category rather than silently imputing medians. Binary survey flags map to `{0, 1}` (`Male = 1, Female = 0`), `Diabetic_Binary` maps `Yes` and `Yes (during pregnancy)` to `1`, `GenHealth` maps ordinally (`Poor = 0` to `Excellent = 4`), `AgeCategory` maps to numeric midpoints (`21` to `82`) and four groups (`Young 18–34`, `Middle 35–54`, `Senior 55–69`, `Elderly 70+`), `BMI_Category` uses WHO's six classes, `Race` uses five one-hot indicators (reference: `American Indian/Alaskan Native`), and `Sleep_Quality` labels `<7 h` as `Short`, `7–9 h` as `Optimal`, and `>9 h` as `Excessive`.

Four domain summaries were computed: `Comorbidity_Count` ($CC \in [0, 6]$: sum of `Stroke`, `Diabetic_Binary`, `Asthma`, `KidneyDisease`, `SkinCancer`, and `DiffWalking`, grouped as `0`, `1`, `2`, `3+`), `Lifestyle_Score` ($\in [0, 100]$: `25` activity + `25` `7–9 h` sleep + `30` non-smoking + `20` non-heavy drinking), `Health_Score` ($\in [4, 26]$, with $G \in \{1, 2, 3, 4, 5\}$ from *Poor* to *Excellent*):

$$\text{Health\_Score} = 4G + 3\cdot\frac{30 - \text{PhysicalHealth}}{30} + 3\cdot\frac{30 - \text{MentalHealth}}{30} \tag{1}$$

and `Risk_Score` ($\in [0, 10]$), used **only for display, BI reporting, and K-Means clustering**—never as an input to any supervised classifier:

$$\text{Risk\_Score} = \min\!\left(10,\; 1.5S + 1.5D + 1.5K_{\text{stroke}} + 1.5B_{\text{risk}} + 1.5\min\!\left(\frac{\text{Age}-18}{62}, 1\right) + 0.5(1-PA) + 0.5A + 1.5\min\!\left(\frac{CC}{3}, 1\right)\right) \tag{2}$$

where $S$ = smoking, $D$ = diabetes, $K_{\text{stroke}}$ = stroke, $B_{\text{risk}} \in \{0.0, 0.3, 0.7, 1.0, 1.5\}$ = stepped BMI risk (`<18.5: 0.3`, `18.5–25: 0.0`, `25–30: 0.3`, `30–35: 0.7`, `35–40: 1.0`, `≥40: 1.5`), $PA$ = physical activity, $A$ = heavy alcohol use, and $CC$ = comorbidity count. Synthetic state and date columns created for BI demos are rejected at load time by the training pipeline.

Four interaction terms (`Age_BMI_Interaction`, `Smoke_Diabetes`, `Comorbidity_Age`, and `Stroke_Kidney`) completed a 34-feature candidate set. On training CV and validation only, we compared that 34-feature matrix against a 30-feature matrix dropping the four BMI-related columns (`BMI`, `BMI_Category`, `BMI_Risk`, `Age_BMI_Interaction`), keeping the 34-feature set only if it added at least `+0.002` validation ROC-AUC. Continuous features were standardized using `StandardScaler` fitted on training rows only.

### D. Models, Tuning, and Imbalance Handling

Seven classifiers were trained on the locked split (`seed = 42`):

1. **`LR_Raw_Baseline`**: L2 Logistic Regression (`C = 1.0`, `class_weight='balanced'`) on the 17 raw columns (`23` encoded features, with 3 `Diabetic` and 5 `Race` dummies), without engineered scores or interactions.
2. **Logistic Regression**: L2-regularized linear model on engineered features.
3. **LightGBM** [10]: leaf-wise gradient boosted trees (`is_unbalance=True`).
4. **XGBoost** [11]: depth-wise histogram boosted trees (`scale_pos_weight = n_neg / n_pos`).
5. **Random Forest** [12]: bagging ensemble (`class_weight='balanced'`).
6. **MLP**: feedforward neural network (`adam`, early stopping). Because scikit-learn's `MLPClassifier` has no `class_weight` argument, its imbalance test compares unweighted training against in-fold SMOTE.
7. **Stacking Ensemble**: 3-fold group-aware out-of-fold predictions from Logistic Regression, LightGBM, XGBoost, and Random Forest combined by a balanced Logistic Regression meta-learner.

Hyperparameters were tuned with Optuna (TPE sampler) [13] and SQLite persistence on a `50,000`-row group-aware training subsample using 3-fold group-aware CV maximizing ROC-AUC (budgets: LR `12`, RF `20`, XGBoost `25`, LightGBM `25`, MLP `15`). Each tuned model then compared class weighting against SMOTE [14] applied strictly inside each training fold, so synthetic points never entered validation folds.

### E. Selection, Calibration, Threshold, XAI, and Clustering

The selection rule was fixed before training. Primary selection used **validation ROC-AUC** (with PR-AUC reported alongside because positives are rare [15]). Among models within `0.002` of the top validation ROC-AUC, we selected the simplest in this order: `LR_Raw_Baseline` (1) → `Logistic_Regression` (2) → `LightGBM` (3) → `XGBoost` (4) → `Random_Forest` (5) → `MLP` (6) → `Stacking_Ensemble` (7).

On validation only, we compared no calibration, Platt scaling (`sigmoid`), and `isotonic` regression using 5-fold group-aware out-of-fold predictions, picking the lowest out-of-fold Brier score. The operating threshold $\tau$ was then chosen on those out-of-fold calibrated validation probabilities by maximizing Youden's *J* [16]:

$$J(\tau) = \text{Sensitivity}(\tau) + \text{Specificity}(\tau) - 1 = \text{TPR}(\tau) - \text{FPR}(\tau) \tag{3}$$

Test-set uncertainty is reported as 95% confidence intervals from `1,000` stratified bootstrap resamples. Automated checks verified that no forbidden columns were used and that confusion-matrix counts, ROC legends, and PR legends matched exported JSON/CSV tables within `0.0001`.

Global SHAP attributions (`TreeExplainer` [17] on `1,000` primary test rows), partial dependence plots (top three inputs), and a 3-fold group-aware learning curve (`9,949` to `49,747` training samples) were computed on the final selected model only.

For respondent segmentation, K-Means (`k = 5`, `n_init = 10`, separate `StandardScaler`) was fitted on training rows only using six features (`BMI`, `Age_Numeric`, `Risk_Score`, `Comorbidity_Count`, `Lifestyle_Score`, `Health_Score`). Clusters were named solely from their **observed training heart disease rate relative to overall training prevalence** (`8.56%`): below `0.5×` = `Low Risk`, above `2.0×` = `High Risk`, and the remaining clusters ordered ascending as `Average Risk A`, `Average Risk B`, and `Average Risk C`.

The trained model, isotonic calibrator, threshold, K-Means artifacts, and shared feature module were also connected to a containerized bilingual (English and Arabic RTL) web interface backed by a star-schema database and BI dashboards, returning calibrated probabilities, screening flags, segment labels, and local SHAP explanations for individual inputs. The interface itself was not evaluated in this study.

---

## IV. Results

### A. BMI Ablation and Imbalance Comparison

Adding the four BMI features raised LightGBM validation ROC-AUC by `+0.000314` (Table III), below the `0.002` cutoff, so the simpler **30-feature** set was used for all engineered models. In the 3-fold CV comparison on the `50,000`-row tuning subsample (Table IV), class weighting (unweighted for MLP) beat in-fold SMOTE in all five tuned model families; the largest drop occurred in the MLP (`−0.0623` ROC-AUC).

**Table III. BMI Feature Ablation on Train CV and Validation Only (`LightGBM`, `class_weight`)**

| Feature Set | Features ($p$) | 3-Fold CV ROC-AUC (± Std) | CV PR-AUC | Val ROC-AUC | Val PR-AUC | Val Brier (Uncal.) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| With BMI (`with_bmi_34`) | 34 | 0.8437 ± 0.0012 | 0.3513 | 0.8392 | 0.3470 | 0.1677 |
| **Without BMI (`no_bmi_30`)** *(selected)* | **30** | **0.8436 ± 0.0013** | **0.3501** | **0.8389** | **0.3465** | **0.1683** |

**Table IV. In-Fold SMOTE vs. Class Weighting on Group-Aware 3-Fold CV (`n = 50,000` Subsample)**

| Model Family | Trials | CW CV ROC-AUC (± Std) | CW CV PR-AUC | SMOTE CV ROC-AUC (± Std) | SMOTE CV PR-AUC | Δ ROC-AUC (SMOTE − CW) | Selected |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | 12 | 0.8428 ± 0.0005 | 0.3512 | 0.8415 ± 0.0005 | 0.3496 | −0.0014 | `class_weight` |
| LightGBM | 25 | 0.8428 ± 0.0007 | 0.3524 | 0.8303 ± 0.0009 | 0.3146 | −0.0125 | `class_weight` |
| XGBoost | 25 | 0.8436 ± 0.0009 | 0.3544 | 0.8329 ± 0.0016 | 0.3273 | −0.0107 | `class_weight` |
| Random Forest | 20 | 0.8397 ± 0.0018 | 0.3445 | 0.8338 ± 0.0019 | 0.3265 | −0.0059 | `class_weight` |
| MLP *(unweighted vs. SMOTE)* | 15 | 0.8433 ± 0.0008 | 0.3510 | 0.7810 ± 0.0064 | 0.2652 | −0.0623 | `unweighted` |

### B. Validation Selection, Calibration, and Test Performance

On validation (Table V), four models sat within `0.002` of the best ROC-AUC (`0.8392`): LightGBM (`0.8392`), MLP (`0.8390`), Stacking Ensemble (`0.8388`), and XGBoost (`0.8378`). LightGBM was the simplest of the four (rank `3`) and also had the highest validation ROC-AUC outright, training in `7.66 s` versus `68.17 s` for Stacking. Its tuned parameters were `n_estimators = 600`, `num_leaves = 15`, `learning_rate = 0.0137`, `min_child_samples = 34`, `subsample = 0.6011`, `colsample_bytree = 0.8472`, `reg_alpha = 0.0650`, `reg_lambda = 0.0473`, and `is_unbalance = True`.

**Table V. Primary Validation Leaderboard (`n = 47,967`, Uncalibrated, `τ = 0.50`, Test Set Locked)**

| Model | Rank | Features | Val ROC-AUC | Val PR-AUC | Val Brier | Val F1 | Val Recall | Val Prec. | Val Acc. | Train (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LightGBM** *(selected)* | **3** | **30** | **0.8392** | **0.3455** | 0.1700 | 0.3372 | 0.8039 | 0.2134 | 0.7296 | 7.66 |
| MLP *(unweighted)* | 6 | 30 | 0.8390 | 0.3447 | 0.0657 | 0.1176 | 0.0651 | 0.6138 | 0.9165 | 46.11 |
| Stacking Ensemble | 7 | 30 | 0.8388 | 0.3448 | 0.1700 | 0.3390 | 0.7946 | 0.2155 | 0.7349 | 68.17 |
| XGBoost | 4 | 30 | 0.8378 | 0.3429 | 0.1703 | 0.3364 | 0.8007 | 0.2129 | 0.7297 | 5.27 |
| Logistic Regression | 2 | 30 | 0.8367 | 0.3404 | 0.1695 | 0.3410 | 0.7802 | 0.2182 | 0.7420 | 4.06 |
| `LR_Raw_Baseline` | 1 | 23 | 0.8366 | 0.3404 | 0.1685 | 0.3434 | 0.7731 | 0.2207 | 0.7471 | 2.51 |
| Random Forest | 5 | 30 | 0.8349 | 0.3381 | 0.1656 | 0.3352 | 0.7912 | 0.2127 | 0.7315 | 11.75 |

Five-fold group-aware out-of-fold calibration on validation selected **isotonic regression** (Brier `0.0658`, log-loss `0.2276`) over Platt scaling (`0.0661`, `0.2284`) and uncalibrated scores (`0.1700`, `0.4972`). Maximizing Youden's *J* on those out-of-fold calibrated validation probabilities gave **$\tau = 0.0933$** ($J = 0.5286$; TPR `0.8131`, TNR `0.7155`). In the deduplicated sensitivity run, isotonic regression also won (val OOF Brier `0.0684` vs. `0.0687` sigmoid and `0.1692` uncalibrated), yielding **$\tau = 0.0748$** ($J = 0.5398$).

Table VI shows all seven models on the primary held-out test set before calibration (`τ = 0.50`). Test discrimination spanned a narrow range from `0.8392` (Random Forest) to `0.8439` (LightGBM). Table VII reports the final calibrated LightGBM results with 95% bootstrap confidence intervals for both the primary and deduplicated runs.

**Table VI. Held-Out Test Comparison — All Seven Models, Primary (`n = 47,967`, Uncalibrated, `τ = 0.50`)**

| Model | ROC-AUC | PR-AUC | Brier | F1 | Recall | Specificity | Precision | Accuracy | TN / FP / FN / TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LightGBM** *(selected)* | **0.8439** | **0.3505** | 0.1691 | 0.3406 | 0.8099 | 0.7243 | 0.2156 | 0.7317 | 31,772 / 12,091 / 780 / 3,324 |
| Stacking Ensemble | 0.8436 | 0.3503 | 0.1689 | 0.3443 | 0.8043 | 0.7317 | 0.2190 | 0.7379 | 32,094 / 11,769 / 803 / 3,301 |
| MLP *(unweighted)* | 0.8433 | 0.3491 | 0.0653 | 0.1105 | 0.0612 | 0.9957 | 0.5718 | 0.9158 | 43,675 / 188 / 3,853 / 251 |
| XGBoost | 0.8427 | 0.3483 | 0.1693 | 0.3404 | 0.8095 | 0.7243 | 0.2155 | 0.7316 | 31,769 / 12,094 / 782 / 3,322 |
| Logistic Regression | 0.8413 | 0.3463 | 0.1685 | 0.3458 | 0.7897 | 0.7401 | 0.2214 | 0.7444 | 32,464 / 11,399 / 863 / 3,241 |
| `LR_Raw_Baseline` | 0.8408 | 0.3461 | 0.1675 | 0.3491 | 0.7819 | 0.7475 | 0.2247 | 0.7505 | 32,789 / 11,074 / 895 / 3,209 |
| Random Forest | 0.8392 | 0.3411 | 0.1650 | 0.3380 | 0.7953 | 0.7277 | 0.2146 | 0.7335 | 31,920 / 11,943 / 840 / 3,264 |

**Table VII. Final Selected LightGBM Test Performance With 1,000-Resample Stratified Bootstrap 95% CIs**

| Run & Operating Point | Threshold ($\tau$) | ROC-AUC (95% CI) | PR-AUC (95% CI) | Brier (95% CI) | Recall (95% CI) | Specificity (95% CI) | Precision (95% CI) | F1 (95% CI) | Accuracy (95% CI) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Primary, Cal. @ Youden** | **0.0933** | **0.8437** (0.8381–0.8494) | **0.3395** (0.3274–0.3519) | **0.0653** (0.0646–0.0660) | **0.8170** (0.8053–0.8285) | **0.7164** (0.7121–0.7208) | **0.2123** (0.2091–0.2159) | **0.3371** (0.3324–0.3423) | **0.7250** (0.7212–0.7291) |
| Primary, Cal. @ `0.50` | 0.5000 | 0.8437 (0.8381–0.8494) | 0.3395 (0.3274–0.3519) | 0.0653 (0.0646–0.0660) | 0.0816 (0.0731–0.0899) | 0.9939 (0.9931–0.9946) | 0.5574 (0.5212–0.5959) | 0.1424 (0.1286–0.1559) | 0.9159 (0.9150–0.9168) |
| Primary, Uncal. @ `0.50` | 0.5000 | 0.8439 | 0.3505 | 0.1691 | 0.8099 | 0.7243 | 0.2156 | 0.3406 | 0.7317 |
| **Sensitivity, Cal. @ Youden** | **0.0748** | **0.8380** (0.8321–0.8435) | **0.3447** (0.3314–0.3570) | **0.0687** (0.0681–0.0695) | **0.8173** (0.8051–0.8288) | **0.7071** (0.7028–0.7116) | **0.2170** (0.2136–0.2203) | **0.3430** (0.3378–0.3477) | **0.7171** (0.7131–0.7213) |

*Note:* Primary calibrated confusion matrix (`τ = 0.0933`, `n = 47,967`): `TN = 31,425`, `FP = 12,438`, `FN = 751`, `TP = 3,353`. Sensitivity calibrated confusion matrix (`τ = 0.0748`, `n = 45,255`): `TN = 29,110`, `FP = 12,056`, `FN = 747`, `TP = 3,342`. All CM, ROC, and PR checks passed within `0.0001`.

![ROC Curves — Primary Test Set](<Machine Learning/outputs/verified/figures/primary/fig_roc_curves.png>)  
*Fig. 1. ROC curves for all seven classifiers on the primary held-out test set (`n = 47,967`, uncalibrated). The curves overlap closely (`0.8392–0.8439`).*

![Precision-Recall Curve — LightGBM Primary](<Machine Learning/outputs/verified/figures/primary/fig_pr_curve.png>)  
*Fig. 2. Precision–recall curve for calibrated LightGBM on the primary test set (`PR-AUC = 0.3395` vs. `0.0856` prevalence baseline).*

![Confusion Matrix — LightGBM Primary](<Machine Learning/outputs/verified/figures/primary/fig_confusion_matrix.png>)  
*Fig. 3. Confusion matrix for calibrated LightGBM at `τ = 0.0933` (`TN = 31,425`, `FP = 12,438`, `FN = 751`, `TP = 3,353`).*

![Calibration Curve — LightGBM Primary](<Machine Learning/outputs/verified/figures/primary/fig_calibration_curve.png>)  
*Fig. 4. Calibration curve on the primary test set (`10` quantile bins). Uncalibrated class-weighted LightGBM overpredicts probabilities (`Brier = 0.1691`); isotonic calibration aligns them with observed rates (`Brier = 0.0653`).*

### C. What the Final Model Relies On

All explanation plots were produced from the final LightGBM model. Table VIII gives the top 12 features by mean `|SHAP|` on `1,000` primary test rows. These values describe model dependence rather than causal effects.

**Table VIII. Top 12 LightGBM Features by Mean `|SHAP|` (`n = 1,000` Primary Test Sample)**

| Rank | Feature | Mean `\|SHAP\|` | Type |
| :---: | :--- | :---: | :--- |
| 1 | `Age_Numeric` | 0.7236 | Engineered midpoint |
| 2 | `Comorbidity_Age` | 0.3949 | Interaction |
| 3 | `Health_Score` | 0.3433 | Composite score |
| 4 | `Sex` | 0.3117 | Raw binary |
| 5 | `GenHealth` | 0.1314 | Raw ordinal |
| 6 | `Smoking` | 0.1068 | Raw binary |
| 7 | `Age_Group` | 0.0985 | Engineered ordinal |
| 8 | `Lifestyle_Score` | 0.0809 | Composite score |
| 9 | `Stroke` | 0.0669 | Raw binary |
| 10 | `PhysicalHealth` | 0.0487 | Raw numeric |
| 11 | `SleepTime` | 0.0456 | Raw numeric |
| 12 | `MentalHealth` | 0.0255 | Raw numeric |

![SHAP Global Importance Bar](<Machine Learning/outputs/verified/figures/primary/fig_shap_bar.png>)  
*Fig. 5. Top 15 features ranked by mean absolute SHAP value for the final LightGBM model (`n = 1,000` test rows).*

![SHAP Beeswarm Plot](<Machine Learning/outputs/verified/figures/primary/fig_shap_beeswarm.png>)  
*Fig. 6. SHAP beeswarm summary for `1,000` test respondents. Higher values of age, `Comorbidity_Age`, male sex (`1`), smoking, and stroke raise log-odds; higher `Health_Score`, `GenHealth`, and `Lifestyle_Score` lower them.*

![Partial Dependence Plots — LightGBM Primary](<Machine Learning/outputs/verified/figures/primary/fig_pdp_final.png>)  
*Fig. 7. Partial dependence plots for the top three LightGBM inputs (standardized units). Values on the vertical axis are uncalibrated model outputs, not calibrated risk probabilities. Model response rises with `Age_Numeric` (~`0.17` to ~`0.60`), rises with `Comorbidity_Age` between `0.3` and `0.85` SD before plateauing and rising above `1.75` SD, and drops as `Health_Score` increases (~`0.46` to ~`0.27`).*

![Learning Curve — LightGBM Primary](<Machine Learning/outputs/verified/figures/primary/fig_learning_curve_final.png>)  
*Fig. 8. Group-aware 3-fold learning curve (`9,949` to `49,747` training rows per fold). Training ROC-AUC falls from `0.9021` to `0.8616` while CV validation ROC-AUC rises from `0.8311` to `0.8414` (gap `0.0710` to `0.0202`).*

### D. Respondent Segments

Five K-Means clusters fitted on training data only and named by observed training prevalence relative to `8.56%` split respondents into one low-rate cluster (`0.71%`), three near-average clusters (`5.69%`, `7.46%`, `8.55%` on test), and one high-rate cluster (`27.92%`), a `39.3×` test contrast (Table IX). Under an earlier heuristic ordering by `Risk_Score`, Cluster `0` (younger adults with mean BMI `38.6` and `5.63%` train HD rate) had been mislabeled High Risk; prevalence-based labeling removed that error. Calibrated LightGBM probabilities matched observed test rates within `0.3` percentage points in every segment. In the deduplicated sensitivity run, the five segments showed the same pattern (`0.83%`, `5.36%`, `8.03%`, `8.95%`, and `28.65%`, with arbitrary cluster IDs permuted by K-Means).

**Table IX. Five Train-Only K-Means Segments Relabeled by Observed Training HD Rate (Primary Analysis)**

| ID | Label *(vs. Train Prev.)* | Train $n$ (%) | Age | BMI | Comorb. | `Risk_Score` | Train HD% | Test $n$ (%) | Test Cal. Prob. | Test Obs. HD% |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 3 | Low Risk (`<0.5×`) | 57,648 (25.8%) | 34.0 | 25.6 | 0.14 | 1.12 | 0.71% | 12,345 (25.7%) | 0.75% | 0.71% |
| 0 | Average Risk A | 27,260 (12.2%) | 48.9 | 38.6 | 0.52 | 3.64 | 5.63% | 5,747 (12.0%) | 5.41% | 5.69% |
| 1 | Average Risk B | 66,418 (29.7%) | 67.5 | 26.2 | 0.38 | 2.31 | 7.71% | 14,329 (29.9%) | 7.67% | 7.46% |
| 2 | Average Risk C | 42,308 (18.9%) | 56.1 | 26.5 | 0.38 | 3.29 | 8.28% | 8,885 (18.5%) | 8.27% | 8.55% |
| **4** | **High Risk** (`>2.0×`) | 30,227 (13.5%) | 67.5 | 31.4 | 2.17 | 5.57 | **28.45%** | 6,661 (13.9%) | **28.19%** | **27.92%** |

---

## V. Discussion

The main empirical finding is how little model choice mattered on this dataset. The selected LightGBM model exceeded a logistic regression on raw survey columns by `0.0031` in uncalibrated test ROC-AUC (`0.8439` vs. `0.8408`), and engineered LightGBM exceeded engineered logistic regression (`0.8413`) by `0.0026`. Most of the predictive signal is already present in the raw indicators. Where interpretability and simple coefficients matter most, logistic regression is a defensible choice; LightGBM was picked under our pre-specified rule because it led validation ROC-AUC, matched or beat more complex models (`MLP`, `Stacking`), supports exact TreeSHAP, and trained nearly nine times faster than Stacking.

Calibration and threshold choice had a far larger practical effect than small AUC differences. Before calibration, class-weighted LightGBM systematically overpredicted probabilities (`Brier = 0.1691`). Isotonic regression cut Brier score to `0.0653` at a small PR-AUC cost (`0.3505 → 0.3395`) caused by step-function ties. After calibration, leaving the decision cutoff at `0.50` reduced recall from `0.8170` to `0.0816` while pushing accuracy to `0.9159`—a misleading headline. Moving the threshold to `τ = 0.0933` (chosen on validation out-of-fold calibrated scores) recovered `81.7%` recall near the cohort's natural prevalence.

Results from prior BRFSS studies are not directly comparable to ours or to each other because survey waves, preprocessing steps, class-imbalance treatments, test splits, and reported averaging schemes differ across papers [4]–[7]. In our controlled CV test, in-fold SMOTE lowered ROC-AUC for every tuned model family evaluated at natural prevalence, dropping MLP ROC-AUC by `0.0623`. The full and deduplicated runs use different held-out test sets (`n = 47,967` with `8.56%` positive vs. `n = 45,255` with `9.04%` positive), so we report both without treating the difference as an effect of deduplication: the full run reached ROC-AUC `0.8437` (`0.8381–0.8494`) and PR-AUC `0.3395` (`0.3274–0.3519`), while the deduplicated run reached ROC-AUC `0.8380` (`0.8321–0.8435`) and PR-AUC `0.3447` (`0.3314–0.3570`). On the deduplicated extract, Tangprasert et al. [8] reported ROC-AUC `0.8362`, which is close to our deduplicated test result. Similarly, naming K-Means clusters by observed training prevalence avoided mislabeling younger respondents with high BMI (`5.69%` test HD rate) as high risk.

---

## VI. Limitations

- **Self-reported cross-sectional data.** All predictors and outcomes come from one telephone interview, with no blood pressure, lipid, HbA1c, troponin, or ECG measurements. Recall errors and undiagnosed disease add label noise, and no claim about causality or future risk is supported.
- **Reverse association in health ratings.** `GenHealth` and `Health_Score` rank among the top five SHAP inputs, but poor self-rated health can follow an existing heart disease diagnosis rather than precede it.
- **Missing survey weights and respondent IDs.** The cleaned extract omits BRFSS sampling weights, strata, primary sampling units, and IDs. Results describe unweighted record-level performance rather than national U.S. estimates, and duplicate rows cannot be confirmed as repeated interviews.
- **Single validation split and prior exploration.** One validation set was used for model selection, calibration, and threshold choice. In addition, earlier exploratory versions of this project were evaluated on other splits of the same CSV file, so the final test rows were not entirely new to the author.
- **Low precision at high recall.** At `21.2%` precision, roughly four in five positive flags are false positives (`12,438` FP vs. `3,353` TP). The model is unsuitable for standalone diagnosis.
- **Scope and synthetic BI fields.** No external dataset or age/sex/race subgroup calibration audit was run. The learning curve capped training size at `49,747` rows per fold to bound runtime. The companion web interface was not evaluated in this study, and optional geographic/date fields in the BI layer are synthetic and excluded from modeling.

---

## VII. Conclusion

On the 2020 CDC BRFSS extract, non-clinical survey answers separated respondents reporting heart disease from those who did not with a held-out test ROC-AUC of `0.8437` (95% CI `0.8381–0.8494`; `0.8380` after removing exact duplicates). A logistic regression on raw survey columns performed nearly as well (`0.8408` uncalibrated test ROC-AUC). Class weighting beat in-fold SMOTE for every tuned model family, isotonic calibration reduced test Brier score from `0.1691` to `0.0653`, and threshold selection on calibrated validation scores (`τ = 0.0933`) was required to retain useful recall (`0.8170`, precision `0.2123`). Train-only K-Means clustering separated test respondents from `0.71%` to `27.92%` observed prevalence. Future work should test models without subjective health proxies, check calibration across age, sex, and race subgroups, and validate on external longitudinal cohorts with clinical measurements.

---

## AI Assistance

AI tools were used to help refactor the analysis code and to draft and edit the manuscript. The author ran the experiments and takes responsibility for the content.

---

## References

[1] World Health Organization, "Cardiovascular diseases (CVDs): Fact sheet," 31 July 2025. [Online]. Available: https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases-(cvds)  
[2] Centers for Disease Control and Prevention, "Behavioral Risk Factor Surveillance System (BRFSS)," 2020. [Online]. Available: https://www.cdc.gov/brfss/  
[3] A. Moore and M. Bell, "XGBoost, a novel explainable AI technique, in the prediction of myocardial infarction: A UK Biobank cohort study," *Clin. Med. Insights Cardiol.*, vol. 16, 2022, doi: 10.1177/11795468221133611.  
[4] L. Deng, K. Lu, and H. Hu, "An interpretable LightGBM model for predicting coronary heart disease: Enhancing clinical decision-making with machine learning," *PLOS ONE*, p. e0330377, 2025, doi: 10.1371/journal.pone.0330377.  
[5] S. Q. Sultan, N. Javaid, N. Alrajeh, and M. Aslam, "Machine learning-based stacking ensemble model for prediction of heart disease with explainable AI and K-fold cross-validation: A symmetric approach," *Symmetry*, vol. 17, no. 2, p. 185, 2025, doi: 10.3390/sym17020185.  
[6] Y. Chen, L. Chong, Z. Bao, S. Wang, Y. Wang, and Y. Feng, "An interpretability heart disease prediction model based on stacking ensemble with SHAP," *Front. Mol. Biosci.*, vol. 12, p. 1763157, 2026, doi: 10.3389/fmolb.2025.1763157.  
[7] M. Imani et al., "Predicting cardiovascular diseases using imbalanced data: An XGBoost-based analysis of the 2022 BRFSS dataset," *Am. Heart J. Plus*, vol. 63, p. 100719, 2026, doi: 10.1016/j.ahjo.2026.100719.  
[8] S. Tangprasert, S. Chantasen, N. Bhumpenpein, Y. Nilsiam, and S. Nuchitprasitchai, "Explainable machine learning for cardiovascular disease prediction using BRFSS health indicators," *IJACSA*, vol. 17, no. 8, pp. 126–134, 2026. [Online]. Available: https://thesai.org/Downloads/Volume17No8/Paper_13-Explainable_Machine_Learning_for_Cardiovascular_Disease_Prediction.pdf  
[9] K. Pytlak, "Personal Key Indicators of Heart Disease," Kaggle, 2022. [Online]. Available: https://www.kaggle.com/datasets/kamilpytlak/personal-key-indicators-of-heart-disease  
[10] G. Ke et al., "LightGBM: A highly efficient gradient boosting decision tree," in *NeurIPS*, vol. 30, 2017, pp. 3146–3154.  
[11] T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. ACM SIGKDD*, 2016, pp. 785–794, doi: 10.1145/2939672.2939785.  
[12] L. Breiman, "Random forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.  
[13] T. Akiba, S. Sano, T. Yanase, T. Ohta, and M. Koyama, "Optuna: A next-generation hyperparameter optimization framework," in *Proc. ACM SIGKDD*, 2019, pp. 2623–2631.  
[14] N. V. Chawla, K. W. Bowyer, L. O. Hall, and W. P. Kegelmeyer, "SMOTE: Synthetic minority over-sampling technique," *JAIR*, vol. 16, pp. 321–357, 2002, doi: 10.1613/jair.953.  
[15] T. Saito and M. Rehmsmeier, "The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets," *PLOS ONE*, vol. 10, no. 3, p. e0118432, 2015, doi: 10.1371/journal.pone.0118432.  
[16] W. J. Youden, "Index for rating diagnostic tests," *Cancer*, vol. 3, no. 1, pp. 32–35, 1950.  
[17] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *NeurIPS*, vol. 30, 2017, pp. 4766–4777.  
