# RBI NPA Early Warning System (EWS) — Dual-Tier SupTech, Research & BI Suite

![CI](https://github.com/rdnk2004/NPA-RBI/actions/workflows/ci.yml/badge.svg)

This repository implements a reproducible **Supervisory Technology (SupTech) Early Warning System (EWS)** inspired by the Reserve Bank of India's (RBI) offsite banking surveillance workflow. Using public RBI **Database on Indian Economy (DBIE)** / **Statistical Tables Relating to Banks in India** returns alongside macroeconomic series, it combines **two-tier econometric panel estimation**, **regularized gradient-boosted trees (XGBoost)**, **TreeSHAP explainability**, **strict out-of-time & rolling-origin validation**, **historical macro stress testing**, and a **3-page interactive Power BI Project (PBIP)**.

- **Live Power BI Web Dashboard:** [Open Interactive 3-Page Dashboard](https://app.powerbi.com/view?r=eyJrIjoiYjgwOTdmNDUtMGM5MS00OWFhLWFkNTctMmI5ZGVlNjdkMmQyIiwidCI6IjBjNzRkZTQ2LTJhMGUtNDg2MC1iZGE5LWYzNGUwN2I5MzFkNCJ9)
- **Local Power BI Source Project:** [NPA_EWS_Dashboards.pbip](powerbi/NPA_EWS_Dashboards/NPA_EWS_Dashboards.pbip)

---

## Repository Structure

* **`src/npa_ews/`**: Tested, modular core Python package.
  * `config.py`: Central source of truth for features, targets, PCA thresholds (`6%`, `9%`, `12%`), temporal split cutoffs (`<=2021` train / `>=2022` test), and data-sufficiency rules.
  * `data_builder.py`: Automated parser reconstructing both `banking_panel.csv` (restoring pre-2018 PSB totals from SBI Associates + Nationalised Banks) and `bank_level_panel.csv` from the 6 RBI Excel files.
  * `data.py`: Schema validation, duplicate-key guards, `MAX_ACTUAL_YEAR` bounds, and automatic `group_reliability()` `LOW CONFIDENCE` tagging.
  * `models/panel_fe.py`: Fixed-effects panel regression with recovered entity intercepts for out-of-sample checks.
  * `models/dynamic_panel.py`: Dynamic panel (`FE` + First-Differenced IV) estimators capturing NPA persistence.
  * `models/xgb_model.py`: XGBoost classifiers/regressors and TreeSHAP explainability across bank-level and macro-group panels.
  * `validation.py`: Walk-forward / out-of-time cross-validation benchmarked against `Naive Persistence` and `Pooled OLS`.
  * `stress.py`: Calibrated crisis shocks (`Mild: IL&FS 2019`, `Severe: AQR 2017`, `Tail: COVID FY21`), 1,000-draw block-bootstrap confidence intervals, breach probabilities, and FY2024 bank-level CRAR capital depletion simulation.
  * `api.py` & `schemas.py`: Typed FastAPI REST service exposing macro, stress, validation, narrative, and bank-level surveillance endpoints.
  * `narrative.py` & `cli.py`: Optional Anthropic API risk-narrative generator (degrades gracefully if `ANTHROPIC_API_KEY` is unset) and `npa-ews` CLI entrypoint.
* **`scripts/`**: Standalone reproduction, dashboard, and report generators.
  * `reproduce_paper_tables.py`: Reproduces paper tables and statistical diagnostics end-to-end.
  * `rolling_origin_check.py`: 8-year (`FY2017–FY2024`) expanding-window ROC-AUC robustness check.
  * `build_powerbi_dashboards.py`: Exports 6 Power BI CSV tables into `powerbi/data/` and builds the PBIP report + TMDL semantic model.
  * `build_powerbi_report_docx.py` & `build_week3_methodology_docx.py`: Generates clean academic `.docx` deliverables into `reports/`.
* **`datasets/`**: Official RBI source workbooks (`F2_ECON.xlsx`, `F3_CRAR.xlsx`, `F4_GNPA.xlsx`, `F5_T11.xlsx`, `F6_T10.xlsx`, `F7_NPA_MOVEMENT.xlsx`) and processed panels (`bank_level_panel.csv`, `banking_panel.csv`, `macro_annual.csv`, `gnpa_clean.csv`).
* **`powerbi/`**: 3-dashboard Power BI Project (`NPA_EWS_Dashboards.pbip`, 40 visuals, 25 DAX measures) and cleaned datasets (`powerbi/data/`).
* **`papers/`**: IEEE manuscript (`IEEE_NPA_EWS_Research_Paper.md/.tex/.docx`), literature review & gap analysis (`Literature_Review_and_Research_Gap_Analysis.md/.docx`), and project abstract documents.
* **`reports/`**: Formatted Word deliverables (`NPA_EWS_PowerBI_Assignment_Report.docx` and `Week3_Methodology_and_Data_Collection.docx`).
* **`frontend/`**: Streamlit client consuming the FastAPI service over HTTP (`frontend/app.py`, `frontend/client.py`).
* **`notebooks/` & `outputs/`**: Exploratory scripts (`01`–`05`) and exported analytical figures/CSVs.
* **`policy_note/`**: Supervisory policy brief (`policy_note/npa_ews_policy_brief.md`).
* **`tests/`**: `pytest` suite (**81 tests** across 12 test modules) enforcing schema checks, anti-leakage boundaries, baseline arithmetic, dynamic panel estimators, stress tests, API contracts, and client behavior.

---

## Core Empirical Findings

### 1. Dual-Tier Data Architecture & Honest Small-Sample Accounting
* **Tier 1 (Granular Bank-Level Panel, `bank_level_panel.csv`):** `1,842` raw bank-year records (`135` entities, `FY2004–FY2025`); **`649` model-ready observations across `87` banks (`FY2013–FY2024`)** containing `248` next-year PCA Risk Threshold 1 breaches (`GNPA >= 6.0%`), split strictly into `493` training rows (`FY2013–FY2021`, `226` breaches) and `156` out-of-time test rows (`FY2022–FY2024`, `22` breaches).
* **Tier 2 (Restored Macro Bank-Group Panel, `banking_panel.csv`):** `74` raw group-year rows (`FY2004–FY2025`); **`40` model-ready observations** across 4 groups (`Foreign = 12`, restored `PSB = 12`, `Private = 12`, `SFB = 4`). Because Small Finance Banks were licensed later and yield only `n = 4` model-ready group rows, every SFB sector estimate is automatically flagged **`LOW CONFIDENCE`** by `data.group_reliability()`.

### 2. Primary Leading Drivers (Econometrics & TreeSHAP)
Both panel regressions and gradient-boosted trees independently converge on bank profitability and provisioning resilience as the strongest early-warning signals:
* **Return on Assets (`ROA`)** is the top predictive driver in both tiers (**`1.125 pp`** mean `|SHAP|` at the bank level; **`1.454 pp`** at the macro-group level), moving inversely with next-year GNPA.
* **Two-Year Lagged Credit Growth** (`0.413 pp` Tier 1; `0.097 pp` Tier 2), **GDP Growth** (`0.404 pp` Tier 1; `0.062 pp` Tier 2), **Provision Coverage Ratio (`PCR`)** (`0.316 pp` Tier 1; `0.709 pp` Tier 2), and **Credit-Deposit Ratio (`CD Ratio`)** (`0.254 pp` Tier 1) provide secondary balance-sheet and cyclical signals, followed by **Policy Repo Rate** and **CPI Inflation**.

### 3. Out-of-Time Validation — Baseline Discipline
Evaluating models strictly on unseen `FY2022–FY2024` bank-year records (`N = 156`) demonstrates why persistence must always be benchmarked:

| Model & Information Regime | MAE (%) | RMSE (%) | ROC-AUC (95% CI) | Accuracy (%) |
| :--- | :---: | :---: | :---: | :---: |
| **Naive Persistence (`GNPA_t`)** | **1.74** | **3.41** | **0.916** (`0.831–0.983`) | **84.0** |
| **Regime B XGBoost (`+GNPA_t`)** | 2.48 | 3.84 | 0.907 (`0.813–0.981`) | 82.1 |
| **Regime B Logit (`+GNPA_t`)** | 2.70 | 4.16 | 0.872 (`0.764–0.965`) | 76.9 |
| **Regime B Random Forest (`+GNPA_t`)** | 2.96 | 4.12 | 0.868 (`0.750–0.961`) | 80.8 |
| **Regime A XGBoost (`No GNPA_t`)** | 3.22 | 4.45 | 0.710 (`0.587–0.824`) | 76.3 |
| **Regime A Random Forest (`No GNPA_t`)** | 3.15 | 4.49 | 0.692 (`0.557–0.815`) | 71.2 |
| **Regime A Logit / OLS (`No GNPA_t`)** | 6.42 | 7.78 | 0.650 (`0.485–0.809`) | 63.5 |

Across an 8-year **expanding-window rolling check (`FY2017–FY2024`)**, Naive Persistence and Regime B XGBoost tie at **`0.934` mean ROC-AUC**, whereas Regime A XGBoost averages **`0.814` ROC-AUC** (vs. `0.714` for Logit Regime A) — showing that machine learning adds real risk-ranking signal when current GNPA is withheld, while matching inertia rather than dramatically beating it when current GNPA is known.

### 4. Macro Stress Testing (`Tier 2`) & FY2024 Capital Depletion (`n = 65` Banks)
Applying calibrated historical shocks from FY2024 baselines (1,000 bootstrap draws):

| Bank Group | Baseline (FY24) | Mild Stress (`IL&FS 19`) | Severe Stress (`AQR 17`) | Tail Risk (`COVID 21`) | Tail 90% CI | Breach Prob (`>6%`) | Confidence |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PSB** | 3.47% | 4.34% | 5.52% | **6.93%** | `[4.80%, 8.05%]` | **80.7%** | `reliable (n=12)` |
| **SFB** | 2.43% | 3.30% | 4.48% | 5.89% | `[3.76%, 7.00%]` | 38.7% | `LOW CONFIDENCE (n=4)` |
| **Private** | 1.85% | 2.72% | 3.90% | 5.31% | `[3.18%, 6.43%]` | 12.5% | `reliable (n=12)` |
| **Foreign** | 1.19% | 2.06% | 3.24% | 4.65% | `[2.52%, 5.77%]` | 2.9% | `reliable (n=12)` |

Simulating the Tail Risk (`+3.46 pp` GNPA shock) individually across **`65` active reporting banks in FY2024** shows capital cushions absorbing losses cleanly: mean CRAR moves from `16.42%` to `12.52%` (PSB), `18.20%` to `14.71%` (Private), `23.41%` to `20.14%` (SFB), and `34.63%` to `31.03%` (Foreign), with **`0` banks breaching the RBI's `9%` statutory CRAR minimum**.

---

## How to Run

### Install
```bash
pip install -e ".[dev]"
```
*(An exact frozen environment snapshot is also available in `requirements-lock.txt`.)*

### Run the CLI, Paper Reproduction & Power BI Builders
```bash
npa-ews run                             # full pipeline: FE + XGBoost + stress + validation
python scripts/reproduce_paper_tables.py
python scripts/rolling_origin_check.py
python scripts/build_powerbi_dashboards.py
```

### Run the FastAPI Server & Streamlit UI
```bash
npa-ews serve                           # http://127.0.0.1:8000 (Swagger at /docs)
streamlit run frontend/app.py           # http://localhost:8501 (in a second terminal)
```
Core API routes: `GET /drivers`, `GET /validation`, `GET /reliability`, `GET /scenarios`, `GET /stress`, `POST /stress/custom`, `POST /narrative`, `GET /bank-level/summary`, and `GET /bank-level/pca-models`.

### Run the Test Suite
```bash
pytest -p no:cov -p no:typeguard
```
*(All **81 tests** pass covering schema integrity, anti-leakage splits, baseline math, dynamic panels, bootstrap stress intervals, API contracts, and frontend client calls.)*

---

## Policy & Academic Outputs
- **Policy Brief:** [policy_note/npa_ews_policy_brief.md](policy_note/npa_ews_policy_brief.md)
- **IEEE Research Paper:** [papers/IEEE_NPA_EWS_Research_Paper.md](papers/IEEE_NPA_EWS_Research_Paper.md) | [papers/IEEE_NPA_EWS_Research_Paper.docx](papers/IEEE_NPA_EWS_Research_Paper.docx)
- **Literature Review & Gap Analysis:** [papers/Literature_Review_and_Research_Gap_Analysis.docx](papers/Literature_Review_and_Research_Gap_Analysis.docx)
- **Power BI Assignment Report:** [reports/NPA_EWS_PowerBI_Assignment_Report.docx](reports/NPA_EWS_PowerBI_Assignment_Report.docx)
- **Week 3 Methodology Deliverable:** [reports/Week3_Methodology_and_Data_Collection.docx](reports/Week3_Methodology_and_Data_Collection.docx)
