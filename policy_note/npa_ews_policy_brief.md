# Policy Brief: A Data-Driven Early Warning System (EWS) for NPA Stress in Indian Banks
**TO:** The Executive Director, Department of Supervision, Reserve Bank of India  
**FROM:** Young Professional (YP) Division, Macro-Financial Surveillance Unit  
**DATE:** December 2, 2026  
**SUBJECT:** Operationalizing a Dual-Tier SupTech Early Warning System (EWS) using Dynamic Panel Econometrics, Explainable AI (TreeSHAP), Out-of-Time Baseline Discipline, and Bank Solvency Stress Testing

---

## 1. Executive Summary & Context

India's 2015–18 non-performing asset (NPA) cycle—during which Public Sector Bank (PSB) Gross NPAs (GNPAs) peaked at 16.91% in FY2018—demonstrated the high macro-financial cost of delayed balance-sheet recognition. Bank-level earnings compression and deteriorating provisioning buffers were visible ahead of formal asset-quality deterioration, highlighting the need for transparent offsite monitoring tools.

This policy brief presents an updated, two-tier **Supervisory Technology (SupTech) Early Warning System (EWS)** grounded in official Reserve Bank of India (**DBIE / Statistical Tables Relating to Banks in India**) returns spanning **FY2004–FY2025** (`F2_ECON`, `F3_CRAR`, `F4_GNPA`, `F5_T11`, `F6_T10`, `F7_NPA_MOVEMENT`). The system resolves historical data fragmentation by constructing both:
- **Tier 1 (Granular Bank-Level Longitudinal Panel):** `1,842` raw bank-year records (`135` entities, FY2004–FY2025), yielding **`649` model-ready observations across `87` scheduled commercial banks (`FY2013–FY2024`)** with `248` forward Prompt Corrective Action (PCA) Risk Threshold 1 breaches (`GNPA >= 6.0%`).
- **Tier 2 (Restored Macro Bank-Group Panel):** `74` raw group-year observations (`FY2004–FY2025`), yielding **`40` model-ready group observations** across `4` RBI categories (`Foreign = 12`, restored `PSB = 12`, `Private = 12`, and `SFB = 4`) by reconnecting pre-2018 *SBI & Associates* and *Nationalised Banks* series prior to consolidation.

**This brief highlights three operational takeaways for offsite supervision:**
1. **Cross-Method Convergence on Leading Risk Signals (Findings 1 & 2):** Dynamic panel regressions (`FE` and First-Differenced IV) and regularized gradient-boosted trees (`XGBoost + TreeSHAP`) independently identify **Return on Assets (`ROA`)** as the dominant leading indicator of future bad loans (`1.125 pp` mean `|SHAP|` at bank level; `1.454 pp` at macro-group level), supported by **Provision Coverage Ratio (`PCR`)**, lagged credit expansion (`Credit Growth t-2`), and **GDP Growth**.
2. **Baseline Discipline & Two-Regime Predictive Honesty (Finding 3):** Strict out-of-time evaluation (`FY2022–FY2024`, `N = 156`) and an 8-year expanding-window rolling check (`FY2017–FY2024`) show that **Naive Persistence** (`0.916` holdout ROC-AUC; `1.74%` MAE) is statistically tied with full-information `XGBoost` (`0.907` ROC-AUC; `2.48%` MAE) because bad loans evolve with strong inertia. However, when current GNPA is intentionally withheld (**Regime A: Covariates Only**), `XGBoost` recovers **`0.710` ROC-AUC** (`0.814` rolling mean vs. `0.714` for Logit), demonstrating genuine forward-looking risk signal from profitability and balance-sheet ratios alone.
3. **Stress Resilience Alongside Explicit Small-Sample Tags (Findings 4 & 5):** Under a calibrated COVID-FY2021 tail macro shock (`+3.46 pp` sector GNPA shock), restored PSB projections reach `6.93%` (`90% CI [4.80%, 8.05%]`, `80.7%` probability of breaching `6%` GNPA), yet bank-level FY2024 capital simulations across **`65` active banks** confirm **`0` banks fall below the RBI's `9%` statutory CRAR minimum**. Meanwhile, Small Finance Banks (`SFB`, `n = 4`) remain permanently tagged `LOW CONFIDENCE` due to post-2016 licensing history.

---

## 2. Data & Dual-Tier Methodology

* **Official Data Sources:** Six RBI DBIE / Statistical Tables Relating to Banks workbooks (`F4_GNPA.xlsx`, `F5_T11.xlsx`, `F6_T10.xlsx`, `F3_CRAR.xlsx`, `F7_NPA_MOVEMENT.xlsx`, and `F2_ECON.xlsx`) normalized across entity consolidations (`LIMITED -> LTD`, deduplication, `-`/`..` sanitization, PCR `0%–100%` clipping, and merger growth filtering outside `[-80%, +200%]`).
* **Tier 1 Panel (`bank_level_panel.csv`):** Strict temporal split with zero overlap — **`493` training observations (`FY2013–FY2021`, `226` PCA breaches)** and **`156` out-of-time test observations (`FY2022–FY2024`, `22` PCA breaches)** — plus an expanding-window rolling origin protocol covering `FY2017–FY2024`.
* **Tier 2 Panel (`banking_panel.csv`):** Restores continuous pre-2018 PSB history (`n = 12` usable observations each for Foreign, PSB, and Private; `n = 4` for SFB). SFB estimates are automatically gated with `LOW CONFIDENCE` metadata in code (`data.group_reliability()`).
* **Econometric Estimators:** Bank-level Dynamic Panel Fixed Effects and First-Differenced Instrumental Variable (`FD-IV`) estimators alongside sector-level Fixed Effects (`FE`), predicting next-year GNPA (`t+1`) from `ROA`, `PCR`, `CD Ratio` (Tier 1), `Credit Growth (t-2)`, `GDP Growth`, `Policy Repo Rate`, and `CPI Inflation`.
* **Two-Regime Machine Learning & Explainability:** Evaluates `XGBoost`, `Random Forest`, and `Logistic/OLS` under **Regime B (Full Information: covariates + current `GNPA_t`)** versus **Regime A (Covariates Only: `GNPA_t` withheld)**, interpreted via exact `TreeSHAP` values and benchmarked directly against `Naive Persistence`.
* **Macro Stress Testing & FY2024 Capital Depletion:** Applies three calibrated historical shocks — **Mild Stress (`IL&FS 2019`)**, **Severe Stress (`AQR 2017`)**, and **Tail Risk (`COVID FY21`)** — using `1,000`-draw block bootstrapping for 90% confidence intervals and PCA breach probabilities, followed by a bank-by-bank solvency pass (`n = 65` active banks in `FY2024`) testing whether stressed provisioning reduces any bank's `CRAR` below `9.0%`.

---

## 3. Core Empirical Findings

### Finding 1: Dynamic Panel Econometrics Isolate Earnings and Policy Transmission
Controlling for lagged NPA persistence and bank fixed heterogeneity at the granular bank level (`Tier 1`) confirms:
* **Return on Assets (`ROA`):** Estimated slope of **`-1.780`** under Dynamic FE (`-0.993` under FD-IV). Declining bank profitability remains the single clearest internal financial precursor of subsequent bad-loan build-up.
* **Provision Coverage Ratio (`PCR`):** Estimated slope of **`-0.105`** (Dynamic FE) / **`-0.060`** (FD-IV), confirming that thin loss-reserve buffers precede recognized GNPA deterioration.
* **Policy Rate & Funding Conditions:** Higher real policy rates (`-0.517` Dynamic FE; `-0.375` FD-IV) and elevated Credit-Deposit ratios (`-0.062` Dynamic FE) show statistical co-movement, whereas **two-year lagged credit growth** carries a weak direct conditional coefficient (`+0.011` Dynamic FE; `+0.021` FD-IV), indicating that rapid credit expansion should be treated as a predictive/cyclical signal rather than an isolated linear causal lever.

### Finding 2: Bank-Level and Macro-Group TreeSHAP Converge on Core Drivers
`TreeSHAP` global importance across both independent XGBoost tiers aligns closely with econometric findings:

| Explanatory Feature | Tier 1 Bank-Level SHAP (pp) | Tier 2 Macro-Group SHAP (pp) | Supervisory Interpretation |
| :--- | :---: | :---: | :--- |
| **Return on Assets (`ROA`)** | **1.125** | **1.454** | Dominant internal early-warning indicator across both tiers |
| **Credit Growth (`t-2`)** | **0.413** | 0.097 | Captures lagged credit-cycle maturation at individual banks |
| **GDP Growth (%)** | **0.404** | 0.062 | Cyclical borrower repayment capacity driver |
| **Provision Coverage (`PCR`)** | 0.316 | **0.709** | Primary balance-sheet shock-absorber buffer |
| **Credit-Deposit Ratio** | 0.254 | — | Bank-level funding stretch / wholesale reliance |
| **Policy Repo Rate (%)** | 0.075 | 0.077 | Monetary tightening transmission |
| **CPI Inflation (%)** | 0.032 | 0.148 | Nominal inflation backdrop |

### Finding 3: Out-of-Time & Expanding-Window Validation — Naive Persistence Is a Tough Benchmark
Testing strictly on unseen **`FY2022–FY2024` (`N = 156`, `22` PCA breaches)** exposes the critical distinction between full-information inertia and early covariate signal:

| Model & Information Set | MAE (%) | RMSE (%) | ROC-AUC (95% CI) | Accuracy (%) | Precision / Recall (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Naive Persistence (`GNPA_t`)** | **1.74** | **3.41** | **0.916** (`0.831–0.983`) | **84.0** | 46.2 / 81.8 |
| **Regime B XGBoost (`+GNPA_t`)** | 2.48 | 3.84 | 0.907 (`0.813–0.981`) | 82.1 | 42.9 / 81.8 |
| **Regime B Logit (`+GNPA_t`)** | 2.70 | 4.16 | 0.872 (`0.764–0.965`) | 76.9 | 36.0 / 81.8 |
| **Regime B Random Forest (`+GNPA_t`)** | 2.96 | 4.12 | 0.868 (`0.750–0.961`) | 80.8 | 41.3 / **86.4** |
| **Regime A XGBoost (`No GNPA_t`)** | 3.22 | 4.45 | 0.710 (`0.587–0.824`) | 76.3 | 29.7 / 50.0 |
| **Regime A Random Forest (`No GNPA_t`)** | 3.15 | 4.49 | 0.692 (`0.557–0.815`) | 71.2 | 25.5 / 54.5 |
| **Regime A Logit / OLS (`No GNPA_t`)** | 6.42 | 7.78 | 0.650 (`0.485–0.809`) | 63.5 | 23.1 / 68.2 |

Across eight expanding-window test years (`FY2017–FY2024`), **Naive Persistence** (`0.934` mean AUC) and **Regime B XGBoost** (`0.934` mean AUC) are statistically indistinguishable, while **Regime A XGBoost** (`0.814` mean AUC) outperforms linear Logit (`0.714`) and performs strongest ahead of the `FY2017–FY2019` recognition wave (`0.86–0.89` AUC). Consequently, supervisors should treat ML models as structured triaging and driver-monitoring tools alongside persistence tracking—never as magic overrides of baseline inertia.

### Finding 4: Restored Macro Stress Projections & FY2024 Bank Capital Resilience (`n = 65`)
Using the restored Tier 2 panel (`N = 40`) calibrated from FY2024 baselines across 1,000 block-bootstrap draws:

| Bank Group | Baseline (FY24) | Mild Stress (`IL&FS 19`) | Severe Stress (`AQR 17`) | Tail Risk (`COVID FY21`) | Tail 90% CI | Breach Prob (`>6%`) | Data Confidence |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **PSB** | 3.47% | 4.34% | 5.52% | **6.93%** | `[4.80%, 8.05%]` | **80.7%** | `reliable (n=12)` |
| **SFB** | 2.43% | 3.30% | 4.48% | 5.89% | `[3.76%, 7.00%]` | 38.7% | `LOW CONFIDENCE (n=4)` |
| **Private** | 1.85% | 2.72% | 3.90% | 5.31% | `[3.18%, 6.43%]` | 12.5% | `reliable (n=12)` |
| **Foreign** | 1.19% | 2.06% | 3.24% | 4.65% | `[2.52%, 5.77%]` | 2.9% | `reliable (n=12)` |

**Capital Adequacy Buffer Check (`n = 65` FY2024 Banks):** Crossing a `6.0%` GNPA PCA trigger signals elevated asset-quality scrutiny rather than immediate bank insolvency. Applying the **`+3.46 pp` Tail Risk GNPA shock** directly to all **`65` active reporting banks in FY2024** reduces group-average CRAR buffers from `16.42%` to `12.52%` (`PSB`), `18.20%` to `14.71%` (`Private`), `23.41%` to `20.14%` (`SFB`), and `34.63%` to `31.03%` (`Foreign`), with **`0` out of `65` banks falling below the RBI's `9.0%` statutory CRAR minimum**.

### Finding 5: Resolved PSB Continuity vs. Remaining SFB Sample Boundary
Reconstructing pre-2018 PSB series expanded usable PSB history from `n = 4` to `n = 12` years, lifting PSB stress estimates onto the same 12-year footing as Private and Foreign banks. However, **Small Finance Banks (`SFB`)** remain permanently constrained to **`n = 4`** sector observations because SFB licensing began only in FY2016. Every SFB output across the API, stress tables, and Power BI dashboards automatically preserves its **`LOW CONFIDENCE`** flag.

---

## 4. Policy Recommendations

### Recommendation 1: Pair PCA Watch Triggers With Dual Capital-Absorption Checks
While a severe tail shock yields an `80.7%` probability of aggregate PSBs crossing `6.0%` GNPA, FY2024 solvency simulations confirm strong CRAR buffers across all `65` banks. Offsite surveillance should systematically distinguish **asset-quality watch events (`GNPA >= 6%`)** from **solvency capital strain (`CRAR < 9%`)** rather than treating GNPA spikes in isolation.

### Recommendation 2: Operationalize Covariate Monitoring (`ROA`, `PCR`, `CD Ratio`) With Honest Baseline Benchmarks
Deploy the **Regime A** covariate watchlist (`ROA` deterioration, falling `PCR`, stretched `CD Ratio`, and lagged credit expansion) alongside **Naive Persistence** tracking in supervisory Power BI / SupTech dashboards. Any deployed EWS model must retain real-time persistence benchmarking so supervisors immediately see when balance-sheet ratios add incremental warning beyond inertia.

### Recommendation 3: Expand Quarterly Granularity and Preserve Automated Confidence Gating
Although annual bank-level reconstruction (`87` banks, `649` model-ready rows) resolved the historical PSB gap, newer bank cohorts such as **SFBs (`n = 4`)** remain statistically sparse at annual frequency. Incorporating quarterly Supervisory Returns (`DSB` / `OSMOS`)—while enforcing mandatory `LOW CONFIDENCE` tags whenever cohort sample depth drops below reliability thresholds—will sharpen early warning lead times without overstating precision.

---

## 5. Supervisory Limitations of the System

1. **High Persistence Dominance in Calm Regimes:** When current GNPA is known, full-information ML (`0.907` AUC) matches rather than outperforms Naive Persistence (`0.916` AUC), limiting pure forecasting gains during stable periods.
2. **Small Finance Bank Sample Sparsity (`n = 4`):** Post-2016 licensing limits historical stress-cycle coverage for SFBs at the sector level.
3. **Annual Balance-Sheet Lag:** Public DBIE statements reflect March 31 fiscal snapshots; quarterly interim filings would materially tighten real-time supervisory reaction windows.
4. **Simplified CRAR Shock Transmission:** The 65-bank FY2024 solvency check applies a uniform `+3.46 pp` GNPA shock assuming proportional provisioning absorption rather than heterogeneous bank-level credit-risk beta elasticities.

---
*Updated alongside dual-tier model verification, the interactive 3-page Power BI SupTech suite, and reproducible test validation (`81 passed`).*
