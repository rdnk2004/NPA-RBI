# Early Warning System for Non-Performing Assets in Indian Commercial Banks: An Explainable Machine Learning and Dynamic Econometric Approach

**Author details withheld for double-blind peer review**  
*Code and data repository link withheld for double-blind review*  

---

### Abstract
Non-performing assets (NPAs) threaten financial stability in bank-dominated emerging markets, yet machine-learning early warning systems are often published without benchmarking against simple persistence rules. Using an unbalanced bank-level panel of 87 Indian scheduled commercial banks (649 bank-years, FY2013–FY2024) and a restored four-group sector panel, we evaluate dynamic econometric models, tree-based classifiers and a fixed-effects stress test under strict out-of-time validation. Gross NPA (GNPA) is highly persistent ($\alpha = 0.52$ under dynamic fixed effects; $0.94$ under Anderson–Hsiao IV), and higher return on assets (ROA) and provision coverage precede lower NPAs, consistent with the bad-management hypothesis; credit growth shows no robust linear effect. Out of time (test $n = 156$, with 22 breaches of a 6% GNPA proxy for the Prompt Corrective Action trigger), naive persistence beats every model on forecast error, and a naive classifier (ROC-AUC 0.916) is statistically indistinguishable from full-information XGBoost (0.907); an expanding-window check over eight test years confirms the pattern. Machine learning adds value only when current GNPA is withheld: covariate-only XGBoost reaches an ROC-AUC of about 0.71, with ROA the dominant TreeSHAP driver. A block-bootstrap stress test projects public-sector bank GNPA at 6.93% (90% CI: 4.80–8.05%) under a COVID-style shock. Early warning value therefore lies in profitability signals and honest benchmarking, not in algorithmic complexity.

**Index Terms**—Non-Performing Assets (NPAs), Early Warning Systems, Dynamic Panel Econometrics, Anderson-Hsiao IV, XGBoost, TreeSHAP, Validation Discipline, Prompt Corrective Action, Macroprudential Stress Testing.

---

## I. INTRODUCTION

The solvency, asset quality, and systemic resilience of commercial banks constitute the foundation of economic expansion and monetary transmission in bank-dominated emerging economies [1], [2]. In India, commercial banks intermediate the vast majority of domestic savings and credit allocation. Between 2011 and 2018, the Indian Scheduled Commercial Banking (SCB) sector endured an acute bad-loan accumulation phase, culminating in a peak Gross Non-Performing Asset (GNPA) ratio of 11.2% in March 2018, sequestering over ₹10.36 lakh crore in impaired advances [1], [2].

The historical origins of this stress were rooted in aggressive debt syndication during the 2004–2008 expansion, when lenders underwrote high-volume loans to infrastructure and industrial projects without commensurate risk buffers [3], [4]. Following regulatory delays and macroeconomic slowdowns, banks utilized restructuring schemes (e.g., Corporate Debt Restructuring and 5:25 refinancing) to postpone loss recognition [1], [4]. In late 2015, the Reserve Bank of India (RBI) initiated its Asset Quality Review (AQR), mandating realistic classification of impaired advances [4], [5], resulting in 11 out of 21 Public Sector Banks (PSBs) entering the Prompt Corrective Action (PCA) framework [1], [5].

This history motivates the development of Supervisory Technology (SupTech) Early Warning Systems (EWS). However, empirical early warning modeling faces two well-documented pitfalls: (1) omitting dynamic state-dependence creates specification error, whereas dynamic fixed-effects OLS suffers from Nickell bias in short panels [6]; and (2) as Beutel et al. [7] demonstrated across 15 advanced economies, complex machine learning classifiers frequently fail to outperform parsimonious statistical baselines out-of-sample due to overfitting on limited distress episodes. Furthermore, black-box ensembles encounter supervisory skepticism without interpretable attribution [7], [8].

Rather than asserting algorithmic superiority where none exists, this study prioritizes validation discipline and structural transparency across a two-tier RBI dataset:
1. We assemble an unbalanced micro-panel of 87 model-ready banks ($N = 649$ bank-years over FY2013–FY2024, drawn from 1,842 raw rows across 135 entities over FY2004–FY2025) alongside a restored 4-group sector panel ($N = 40$ group-years, PSB $n = 12$).
2. We estimate Static Fixed Effects, Dynamic Fixed Effects ($\alpha = 0.519, p < 0.001$), and Anderson-Hsiao First-Difference IV [9] ($\alpha = 0.938, p = 0.003$), finding that Return on Assets (ROA) and Provision Coverage Ratio (PCR) are robust leading signals while credit growth is not.
3. We conduct a strictly honest out-of-time benchmark (FY2022–FY2024, $n = 156$), supported by an expanding-window check over eight test years, showing that naive persistence outperforms both linear and tree-based models on continuous error and is statistically indistinguishable from full-information ML classifiers (ROC-AUC 0.916 vs. 0.907).
4. We isolate forward-looking operational/macro signals by withholding current GNPA, where covariate-only XGBoost reaches an AUC of about 0.71 and TreeSHAP [8], [10] ranks ROA first.
5. We implement a block-bootstrap macro stress test (Table III) paired with bank-level CRAR capital depletion accounting.

---

## II. RELATED WORK & THEORETICAL FOUNDATIONS

### A. Theoretical Models of Bank Asset Quality and Credit Cycles
Berger and DeYoung [3] formulated four core hypotheses linking bank operational efficiency, capitalization, and asset quality: *bad luck*, *bad management*, *skimping*, and *moral hazard*. Under the *bad management* hypothesis, operational inefficiencies and deficient credit appraisal Granger-cause subsequent surges in problem loans. Under *moral hazard*, thinly capitalized institutions underwrite high-variance credit under implicit sovereign guarantees [1], [3]. Studies of Greek banks (Louzis et al. [11]), Italian, Greek and Spanish banks (Messai and Jouini [12]), and a cross-country database of banking crises (Ari, Chen, and Ratnovski [13]) corroborate that non-performing loans exhibit strong autoregressive persistence and recover slowly after systemic shocks, driven jointly by GDP slowdowns, interest rate tightening, and profitability erosion.

### B. The Indian Banking NPA Crisis: Institutional Drivers
Acharya [1] and Rajan [4] documented that impaired advances during the 2015–2018 cycle were heavily concentrated in Public Sector Banks, driven by infrastructure concentration, weak project diligence, and extended forbearance. Mishra et al. [14] confirmed high autoregressive persistence and macroeconomic cyclicality in Indian banking panels using dynamic estimators. To codify intervention triggers, the RBI issued its Revised Prompt Corrective Action (PCA) Framework [5], establishing mandatory thresholds on capital adequacy, leverage, and asset quality.

### C. Evolution and Validation Discipline in Supervisory EWS
Early warning frameworks span static probits [3], [12], dynamic panel estimators [9], [15], [16], and regularized machine learning [17]. Crucially, Beutel, List, and von Schweinitz [7] compared early warning models for systemic banking crises across 15 advanced economies and found that machine-learning methods attain a very high in-sample fit but are outperformed by a simple logit model in recursive out-of-sample evaluation. To make tree ensembles inspectable, Lundberg and Lee [10] unified Shapley Additive Explanations (SHAP) and Lundberg et al. [8] derived polynomial-time TreeSHAP, enabling exact additive attribution of non-linear predictions.

---

## III. DATA ARCHITECTURE & FORENSIC RECONCILIATION

Our empirical pipeline integrates two complementary datasets constructed directly from official RBI *Statistical Tables Relating to Banks in India* (F4 Gross NPAs, F5 Key Ratios, F7 NPA Movements) and the Database on Indian Economy (DBIE) [2]:

1. **Tier 1: Bank-Level Micro-Panel:** Raw extraction across FY2004–FY2025 captures **1,842 unbalanced bank-year records** spanning **135 distinct banks** (reflecting post-2016 Small Finance Bank licensing and the 2017–2020 PSB mergers, where pre-2017 SBI associates remain separate reporting entities). Requiring non-missing values for two-year lagged credit growth, Provision Coverage Ratio (which begins in RBI's F7 tables in FY2013), and the 1-year ahead target narrows the model-ready panel to **FY2013–FY2024**, comprising **$N = 649$ bank-years across 87 unique entities**: Private Sector Banks (233 obs, 23 banks), Public Sector Banks (218 obs, 26 banks), Foreign Banks (167 obs, 29 banks), and Small Finance Banks (31 obs, 10 banks; IDBI Bank transitions from PSB to Private in FY2019 per RBI classification).
2. **Tier 2: Restored Macro Bank-Group Panel:** To conduct group-level macro stress testing without reporting breaks, aggregate annual totals from FY2004–FY2025 (74 group-years) restore the pre-2018 PSB series by summing "State Bank of India & Associates" and "Nationalised Banks" prior to RBI's 2018 unified "Public Sector Banks" category. After covariate and target alignment over FY2013–FY2024, this Tier 2 panel provides **$N = 40$ model-ready observations**: PSB ($n = 12$), Private ($n = 12$), Foreign ($n = 12$), and SFB ($n = 4$, licensed from 2016 onward and therefore flagged `LOW CONFIDENCE` under our $n < 8$ reliability rule).

---

## IV. SYSTEM METHODOLOGY & MATHEMATICAL FORMULATION

### A. Static, Dynamic Fixed Effects, and Anderson-Hsiao FD-IV Models
Under a static fixed-effects panel model, asset quality is formulated as:
$$GNPA_{i,t} = \alpha_0 + X_{i,t}^\top \beta + \mu_i + \varepsilon_{i,t} \tag{1}$$
where $\mu_i$ denotes time-invariant bank fixed effects. Incorporating one-year autoregressive persistence yields the Dynamic Fixed Effects (LSDV) specification:
$$GNPA_{i,t} = \alpha GNPA_{i,t-1} + X_{i,t}^\top \beta + \mu_i + \varepsilon_{i,t} \tag{2}$$

Because LSDV suffers from downward Nickell bias in short panels [6], we also estimate the Anderson-Hsiao [9] First-Difference Instrumental Variable (FD-IV) estimator via 2SLS on consecutive-year differences:
$$\Delta GNPA_{i,t} = \alpha \Delta GNPA_{i,t-1} + \Delta X_{i,t}^\top \beta + \Delta \varepsilon_{i,t} \tag{3}$$
using the twice-lagged level $GNPA_{i,t-2}$ as an excluded instrument satisfying:
$$\mathbb{E}[ GNPA_{i,t-2} \cdot \Delta \varepsilon_{i,t} ] = 0 \tag{4}$$

### B. Machine Learning Classification & Regularization (XGBoost)
Under RBI Circular `RBI/2021-22/118` [5], the statutory PCA Risk Threshold 1 trigger is Net NPA $\ge 6.0\%$. Because offsite gross asset monitoring precedes provisioning offsets, we construct a binary gross-NPA distress proxy target ($GNPA \ge 6.0\%$ proxy):
$$Y_{i,t+1}^{\text{PCA}} = \mathbb{I}( GNPA_{i,t+1} \ge 6.0\% ) \tag{5}$$

We deploy Extreme Gradient Boosting (XGBoost) [17], minimizing a regularized empirical loss over $M$ additive trees:
$$\mathcal{L}^{(m)} = \sum_{k=1}^K l\left( y_k, \; \hat{y}_k^{(m-1)} + f_m(x_k) \right) + \Omega(f_m) \tag{6}$$
$$\Omega(f_m) = \gamma T_m + \frac{1}{2} \lambda \sum_{j=1}^{T_m} w_j^2 + \alpha_{\text{reg}} \sum_{j=1}^{T_m} |w_j| \tag{7}$$

To prevent apples-to-oranges benchmarking, we evaluate both **Regime A** (operational/macro covariates excluding $GNPA_t$, matching our Shapley driver model) and **Regime B** (full information including $GNPA_t$) against Naive Persistence ($GNPA_t \ge 6.0\%$).

### C. Game-Theoretic Explainability via TreeSHAP
To make non-linear tree classifications auditable [8], [10], TreeSHAP assigns exact additive attributions $\phi_j$ satisfying local efficiency:
$$\phi_j(f, x) = \sum_{S \subseteq F \setminus \{j\}} \frac{|S|!(|F| - |S| - 1)!}{|F|!} [ f(S \cup \{j\}) - f(S) ] \tag{8}$$
$$f(x) = \phi_0(f) + \sum_{j=1}^{|F|} \phi_j(f, x) \tag{9}$$

### D. Fixed-Effects Stress Test, Block Bootstrap & Capital Depletion
Using the restored Tier 2 bank-group Fixed Effects model ($\hat{\beta}_{\text{FE}}$), scenario shocks $\Delta X^{\text{shock}}$ map directly to projected group GNPAs from FY2024 baselines:
$$GNPA_g^{\text{stressed}} = \max\left( 0, \; GNPA_{g,2024} + \Delta X^{\text{shock}} \hat{\beta}_{\text{FE}} \right) \tag{10}$$

Sampling uncertainty is quantified via a 1,000-draw within-group block bootstrap resampling annual observations per cohort and refitting $\hat{\beta}_{\text{FE}}$. To link aggregate stress to micro-solvency across individual banks active in FY2024 ($n = 65$ with complete CRAR and GNPA), we compute incremental provisioning and post-shock Capital to Risk-Weighted Assets Ratios (CRAR) assuming standard Basel risk-density approximation $RWA_i \approx 0.70 \times A_{i,2024}$ (applying a 70% regulatory PCR fallback for 8 entities missing FY2024 NPA movement entries):
$$\Delta \text{Prov}_i = \left(\frac{\Delta GNPA^{\text{shock}}}{100}\right) \times A_{i,2024} \times PCR_{i,2024} \tag{11}$$
$$CRAR_i^{\text{post}} = \max\left( 0, \; CRAR_i^{\text{pre}} - \left[\frac{\Delta \text{Prov}_i}{0.70 \times A_{i,2024}}\right] \times 100 \right) \tag{12}$$

---

## V. EMPIRICAL RESULTS & DISCUSSION

### A. Econometric Estimation Findings
Table I reports all three panel estimators on Tier 1 data. Lagged GNPA exhibits significant persistence under Dynamic FE ($\alpha = 0.519, p < 0.001$) and a higher estimate of $\alpha = 0.938$ ($p = 0.003$) under Anderson-Hsiao FD-IV [9], which is not subject to the downward Nickell bias [6] of the LSDV estimator. Because the FD-IV standard error is large (0.313), we read the two estimates as a plausible range for persistence (roughly 0.5 to 0.9) rather than as a precise value. Across all three specifications, higher Return on Assets significantly lowers future NPAs ($-2.564$, $-1.780$, and $-0.993$; all $p < 0.001$), and higher Provision Coverage Ratios dampen subsequent GNPA in both dynamic models ($-0.105, p = 0.045$ in Dynamic FE; $-0.060, p = 0.002$ in FD-IV). This is consistent with Berger and DeYoung's [3] "bad management" mechanism.

#### TABLE I: Bank-Level Econometric Estimators (Tier 1 Micro-Panel)
| Variable | Static FE | Dynamic FE (LSDV) | Anderson-Hsiao FD-IV |
| :--- | :--- | :--- | :--- |
| **Lagged GNPA ($\alpha$)** | — | 0.519*** (0.070) | 0.938*** (0.313) |
| **Return on Assets (ROA)** | -2.564*** (0.396) | -1.780*** (0.350) | -0.993*** (0.269) |
| **Credit Growth (t-2)** | -0.019** (0.009) | 0.011 (0.009) | 0.021 (0.014) |
| **Credit-Deposit Ratio** | -0.004*** (0.000) | -0.062 (0.061) | -0.002 (0.018) |
| **Provision Coverage (PCR)** | -0.051 (0.038) | -0.105** (0.052) | -0.060*** (0.020) |
| **GDP Growth (%)** | 0.071 (0.064) | 0.112* (0.068) | 0.035 (0.036) |
| **Policy Repo Rate (%)** | -0.949*** (0.341) | -0.517* (0.300) | -0.375* (0.226) |

*\* $p < 0.10$, \*\* $p < 0.05$, \*\*\* $p < 0.01$. Entity-clustered standard errors in parentheses. Static FE: $N = 649$ (87 banks, Within $R^2 = 0.341$). Dynamic FE: $N = 562$ (83 banks, Within $R^2 = 0.443$). FD-IV2SLS (consecutive differenced years): $N = 456$ (72 banks, $R^2 = -0.293$). Note: Static FE CD-ratio significance reflects one foreign-branch leverage outlier (JSC VTB Bank, FY2016, 10,994%); excluding it yields $-0.057$ ($p = 0.311$), consistent with Dynamic FE.*

**Credit growth.** The credit-boom channel emphasized in accounts of the Indian NPA cycle [1], [4] receives no support from the coefficients on lagged credit growth: it is negative in the static model ($-0.019, p < 0.05$) and statistically insignificant in the dynamic (0.011) and FD-IV (0.021) models. This differs from cross-country evidence in which credit expansions are key predictors of systemic banking crises [7]. Credit growth nevertheless ranks second in TreeSHAP importance for the covariate-only classifier (Section V-C), so it carries predictive information that a linear two-year-lag specification does not capture. Plausible explanations, such as lagged GNPA and ROA absorbing the effect, a non-linear or group-specific relation, or a lag structure that misaligns with stress timing, are not tested here. We therefore treat credit growth as a predictive signal and not as evidence for a causal credit-boom mechanism at the bank level.

### B. Out-of-Time Predictive Performance & Validation Discipline
Training exclusively up to FY2021 ($n = 493$) and testing out-of-time on FY2022–FY2024 ($n = 156$, containing 22 breach events: 18 continuing from $t$, 4 new onsets, and 21 recoveries) yields a sobering validation finding (Table II). First, on continuous level forecasting, Naive Persistence ($GNPA_t$) achieves $\text{MAE} = 1.74\%$, $\text{RMSE} = 3.41\%$, and $R^2 = 0.213$—beating every parametric and tree model on both MAE and RMSE, even when $GNPA_t$ is supplied in Regime B ($\text{XGBoost}+GNPA_t$: MAE 2.48%, RMSE 3.84%; $\text{Pooled OLS}+GNPA_t$: MAE 2.70%, RMSE 4.16%). Without $GNPA_t$ (Regime A), linear models extrapolate poorly (Pooled OLS MAE 6.42%, RMSE 7.78%; Panel FE MAE 6.70%, RMSE 8.08%).

Second, on discrete PCA-proxy breach classification (Table II), a naive persistence classifier (flagging $GNPA_t \ge 6.0\%$, ranked by $GNPA_t$) achieves $\text{ROC-AUC} = 0.916$ [95% CI: 0.829, 0.982], $\text{Accuracy} = 84.0\%$, $\text{Precision} = 46.2\%$, $\text{Recall} = 81.8\%$ (18/22), and $F_1 = 0.590$. Full-information $\text{XGBoost}+GNPA_t$ reaches $\text{ROC-AUC} = 0.907$ [0.813, 0.982] and $\text{Accuracy} = 82.1\%$—statistically indistinguishable from naive persistence (paired bootstrap $p = 0.424$). Only when $GNPA_t$ is intentionally withheld (Regime A) to isolate forward operational/macro risk signals does XGBoost achieve non-trivial ranking power ($\text{ROC-AUC} = 0.710$ [0.576, 0.822], $\text{Accuracy} = 76.3\%$), though its advantage over Logit (0.650) is not statistically significant ($p = 0.398$). This is consistent with Beutel et al.'s [7] caution against overclaiming ML gains over parsimonious persistence rules.

#### TABLE II: Out-of-Time Test Benchmarks (FY2022–FY2024, N = 156, 22 Breaches)
| Model (Feature Set) | MAE | RMSE | ROC-AUC [95% CI] | Accuracy | Recall |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Naive Persistence ($GNPA_t$)** | **1.74%** | **3.41%** | **0.916** [0.829, 0.982] | **84.0%** | 81.8% |
| **Reg. A (No $GNPA_t$): Logit/OLS** | 6.42% | 7.78% | 0.650 [0.471, 0.808] | 63.5% | 68.2% |
| **Reg. A (No $GNPA_t$): Random Forest** | 3.15% | 4.49% | 0.692 [0.547, 0.809] | 71.2% | 54.5% |
| **Reg. A (No $GNPA_t$): XGBoost** | 3.22% | 4.45% | 0.710 [0.576, 0.822] | 76.3% | 50.0% |
| **Reg. B (+$GNPA_t$): Logit/OLS** | 2.70% | 4.16% | 0.872 [0.760, 0.959] | 76.9% | 81.8% |
| **Reg. B (+$GNPA_t$): Random Forest** | 2.96% | 4.12% | 0.868 [0.750, 0.960] | 80.8% | **86.4%** |
| **Reg. B (+$GNPA_t$): XGBoost** | 2.48% | 3.84% | 0.907 [0.813, 0.982] | 82.1% | 81.8% |

*All models evaluated on identical $N = 156$ test observations (22 breaches). Reg. A OLS row pairs Pooled OLS regression (MAE/RMSE) with Logistic Regression classification. Paired bootstrap $p$-values: Reg. A XGBoost vs. Logit $p = 0.398$; Naive vs. Reg. B XGBoost $p = 0.424$. Panel FE (Reg. A) gives MAE 6.70%, RMSE 8.08%.*

**Robustness.** To verify that the single FY2022–FY2024 split does not drive these conclusions, we repeat the classification exercise with an expanding window: for each test year from FY2017 to FY2024, models are trained on all earlier bank-years and evaluated one year ahead. The naive classifier attains an ROC-AUC between 0.82 and 1.00 (mean 0.93). Full-information XGBoost averages 0.93; it exceeds the naive classifier in four years (by at most 0.03) and matches or trails it in the other four. Covariate-only XGBoost (Regime A) trails the naive classifier in all eight years (mean 0.81), although it is most informative during the stress years FY2017–FY2019 (AUC 0.86–0.88) and lower in FY2022–FY2024 (0.67–0.79). Across 30 random seeds on the main split, Regime A XGBoost reaches an AUC of 0.72 with a standard deviation of 0.01 (range 0.69–0.74), so the reported 0.71 lies within ordinary seed variation.

### C. TreeSHAP Game-Theoretic Attribution
On the Regime A covariate-only classifier, global TreeSHAP feature importances [8], [10] indicate that forward distress is primarily associated with Return on Assets (mean $|\text{SHAP}| = 1.125$ pp), followed by two-year lagged credit growth (0.413 pp), GDP growth (0.404 pp), Provision Coverage Ratio (0.316 pp), Credit-Deposit ratio (0.254 pp), policy repo rate (0.075 pp), and CPI inflation (0.032 pp). By comparison, on the aggregate 4-group panel ($N = 40$), ROA also ranks first at 1.454 pp (followed by PCR at 0.709 pp). Both micro and macro evidence point to profitability compression as the leading predictive signal of asset impairment. SHAP importance measures how much the fitted model relies on a variable, not the causal effect of that variable; the high rank of credit growth despite its weak coefficients in Table I is discussed in Section V-A.

### D. Macroeconomic Stress Testing & Bank Capital Depletion
Table III reports the Tier 2 Fixed Effects stress projections ($\text{Within } R^2 = 0.665, N = 40$; ROA $\text{coef} = -3.414$) calibrated to historical RBI stress shocks. Under the COVID-FY21 Tail Risk scenario (GDP $-3.0$ pp, repo $+200$ bps, credit growth $-6.0$ pp, ROA $-0.8$ pp; composite $+3.46$ pp GNPA impact), PSB point-estimate GNPA rises from 3.47% to 6.93% (bootstrap mean 6.68%, 90% CI: [4.80%, 8.05%], 80.7% breach probability). Crucially, restoring pre-2018 PSB history yields $n = 12$ reliable observations for PSBs, Private, and Foreign banks, leaving only Small Finance Banks ($n = 4$, tail risk 5.89%, 90% CI: [3.76%, 7.01%]) flagged as `LOW CONFIDENCE`.

Translating the $+3.46$ pp Tail Risk GNPA shock to individual FY2024 balance sheets across all 65 active banks with complete CRAR data (12 PSBs, 21 Private, 20 Foreign, 12 SFBs) via Eqs. (11)–(12) indicates mean CRAR absorption of 3.90 pp for PSBs (16.42% to 12.52%), 3.49 pp for Private banks (18.20% to 14.71%), 3.60 pp for Foreign banks (34.63% to 31.03%), and 3.27 pp for SFBs (23.41% to 20.14%), with zero banks breaching the 9.0% statutory CRAR minimum due to strengthened post-2021 capital buffers.

#### TABLE III: Restored Group Stress Projections & Tail Uncertainty (Tier 2, N = 40)
| Group | Baseline '24 | Severe (AQR) | Tail Risk (COVID) | 90% Bootstrap CI (Breach Prob) | Confidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Foreign** | 1.19% | 3.24% | 4.65% | [2.52%, 5.77%] (2.9%) | reliable ($n=12$) |
| **Private** | 1.85% | 3.90% | 5.31% | [3.18%, 6.43%] (12.5%) | reliable ($n=12$) |
| **PSB** | 3.47% | 5.52% | 6.93% | [4.80%, 8.05%] (80.7%) | reliable ($n=12$) |
| **SFB** | 2.43% | 4.48% | 5.89% | [3.76%, 7.01%] (38.7%) | LOW ($n=4$) |

*Point estimates from `run_stress_test` on restored `banking_panel.csv` ($N=40$); 90% CIs and PCA breach probabilities ($>6.0\%$) from 1,000 block-bootstrap draws. Groups with $n < 8$ flagged LOW CONFIDENCE.*

---

## VI. LIMITATIONS & POLICY IMPLICATIONS

Three methodological limitations govern interpretation: (1) The out-of-time test partition contains 156 bank-years with 22 breach events (only 4 new onsets), yielding wide confidence intervals and favoring simple persistence; (2) Our classification target uses $GNPA \ge 6.0\%$ as a gross proxy for the statutory Net-NPA PCA trigger [5]; and (3) Group-level stress elasticities rest on $N = 40$ observations, where SFBs ($n = 4$) carry substantial small-sample uncertainty. Tree-ensemble metrics are also sensitive to library versions: across the environments we tested, the Regime A XGBoost ROC-AUC ranged from 0.70 to 0.73, always inside the reported confidence intervals, so no conclusion depends on the third decimal. Our robustness checks reuse the same panel and therefore do not substitute for external validation on other countries or on newly published data.

For supervisory policy, our results support three disciplined practices: (1) **Mandatory Naive Benchmarking:** SupTech classifiers should never be deployed without demonstrating superiority over persistence ($GNPA_t$) out-of-sample; (2) **Profitability-Led Surveillance:** Because ROA dominates both dynamic panel regressions and TreeSHAP rankings, offsite monitoring should treat profitability erosion as a leading indicator of asset deterioration; and (3) **Uncertainty-Aware Stress Testing:** Scenario projections must publish bootstrap intervals and explicit sample-size flags.

---

## VII. CONCLUSION

This study presented a reproducible, validation-disciplined early warning analysis for Indian commercial banks built on a two-tier RBI dataset ($N = 649$ bank-year observations across 87 banks and $N = 40$ restored bank-group observations). Gross NPA is highly persistent (Dynamic FE $\alpha = 0.519$; Anderson-Hsiao FD-IV $\alpha = 0.938$), and higher ROA and provision coverage precede lower NPAs, whereas credit growth shows no robust linear effect. The central finding is negative for algorithmic complexity: out of time, naive persistence beats every model on forecast error, and a naive classifier (ROC-AUC 0.916) is statistically indistinguishable from full-information XGBoost (0.907), a result that persists across eight expanding-window test years. Machine learning contributes only when current GNPA is withheld, where covariate-only XGBoost reaches an AUC of about 0.71 and TreeSHAP ranks ROA first. Supervisors should therefore benchmark any SupTech classifier against persistence, monitor profitability as a leading signal, and publish bootstrap intervals with stress projections, as in our PSB tail-risk estimate of 6.93% (90% CI [4.80%, 8.05%]). Future work should extend the evaluation to bank-level stress testing, additional event windows, and non-linear specifications of the credit-growth channel.

---

## REFERENCES

[1] V. V. Acharya, *Quest for Restoring Financial Stability in India*. New Delhi, India: SAGE Publications, 2020.  
[2] Reserve Bank of India, *Report on Trend and Progress of Banking in India 2023-24*, Reserve Bank of India, Mumbai, India, Dec. 2024.  
[3] A. N. Berger and R. DeYoung, "Problem loans and cost efficiency in commercial banks," *Journal of Banking & Finance*, vol. 21, no. 6, pp. 849–870, Jun. 1997.  
[4] R. G. Rajan, "Note to the Parliamentary Estimates Committee on Bank NPAs," Parliament of India, New Delhi, India, Sep. 2018.  
[5] Reserve Bank of India, "Prompt Corrective Action (PCA) framework for scheduled commercial banks," RBI Circular RBI/2021-22/118, DOS.CO.PPG.SEC.No.4/11.01.005/2021-22, Nov. 2, 2021.  
[6] S. Nickell, "Biases in dynamic models with fixed effects," *Econometrica*, vol. 49, no. 6, pp. 1417–1426, Nov. 1981.  
[7] J. Beutel, S. List, and G. von Schweinitz, "Does machine learning help us predict banking crises?," *Journal of Financial Stability*, vol. 45, Art. no. 100693, Dec. 2019, doi: 10.1016/j.jfs.2019.100693.  
[8] S. M. Lundberg, G. Erion, H. Chen, A. DeGrave, J. M. Prutkin, B. Nair, R. Katz, and S.-I. Lee, "From local explanations to global understanding with explainable AI for trees," *Nature Machine Intelligence*, vol. 2, no. 1, pp. 56–67, Jan. 2020.  
[9] T. W. Anderson and C. Hsiao, "Formulation and estimation of dynamic models using panel data," *Journal of Econometrics*, vol. 18, no. 1, pp. 47–82, 1982.  
[10] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Advances in Neural Information Processing Systems (NeurIPS 2017)*, Long Beach, CA, USA, 2017, pp. 4765–4774.  
[11] D. P. Louzis, A. T. Vouldis, and V. L. Metaxas, "Macroeconomic and bank-specific determinants of non-performing loans in Greece: A comparative study of mortgage, business and consumer loan portfolios," *Journal of Banking & Finance*, vol. 36, no. 4, pp. 1012–1027, Apr. 2012.  
[12] A. S. Messai and F. Jouini, "Micro and macro determinants of non-performing loans," *International Journal of Economics and Financial Issues*, vol. 3, no. 4, pp. 852–860, 2013.  
[13] A. Ari, S. Chen, and L. Ratnovski, "The dynamics of non-performing loans during banking crises: A new database," *European Central Bank Working Paper Series*, no. 2395, Apr. 2020.  
[14] A. K. Mishra, S. Jain, and M. Abid, "Non-performing assets and its determinants in the Indian banking system: An empirical analysis using dynamic panel data models," *International Journal of Finance & Economics*, vol. 26, no. 4, pp. 5948–5962, Oct. 2021.  
[15] M. Arellano and S. Bond, "Some tests of specification for panel data: Monte Carlo evidence and an application to employment equations," *The Review of Economic Studies*, vol. 58, no. 2, pp. 277–297, Apr. 1991.  
[16] R. Blundell and S. Bond, "Initial conditions and moment restrictions in dynamic panel data models," *Journal of Econometrics*, vol. 87, no. 1, pp. 115–143, Aug. 1998.  
[17] T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining (KDD '16)*, San Francisco, CA, USA, 2016, pp. 785–794.  
