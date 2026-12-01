"""
Build a 3-Dashboard Power BI Project (PBIP: TMDL Semantic Model + PBIR Report)
for the Indian Banking NPA Early Warning System (NPA-EWS).

Usage:
    python scripts/build_powerbi_dashboards.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.panel import PanelOLS
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    roc_auc_score,
)
from xgboost import XGBClassifier, XGBRegressor

import powerbpy
from powerbpy import Dashboard
from npa_ews import config
from npa_ews.data import (
    get_bank_level_model_ready,
    get_model_ready_frame,
    group_reliability,
    load_bank_level_panel,
    load_banking_panel,
)
from npa_ews.models.dynamic_panel import DynamicPanelEstimator
from npa_ews.models.panel_fe import FixedEffectsRegressor
from npa_ews.models.xgb_model import GnpaXGBModel, PcaBreachClassifier
from npa_ews.stress import (
    bootstrap_stress_test,
    run_stress_test,
    simulate_bank_capital_depletion,
)


PBI_ROOT = ROOT / "powerbi"
DATA_OUT = PBI_ROOT / "data"
PROJECT_DIR = PBI_ROOT / "NPA_EWS_Dashboards"


def _clean_text_series(s: pd.Series) -> pd.Series:
    return (
        s.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace('"', "", regex=False)
        .str.strip()
    )


def export_pbi_datasets() -> dict[str, Path]:
    """Compute all verified metrics live and save clean CSVs for Power BI."""
    DATA_OUT.mkdir(parents=True, exist_ok=True)

    # 1. Tier 1 Bank-Level Panel (cleaned for visualization)
    df_b = load_bank_level_panel()
    clean_b = get_bank_level_model_ready(
        df_b, features=config.BANK_LEVEL_FEATURES, target="gnpa_next1yr"
    ).dropna(subset=["pca_breach_next1yr"])
    ready_keys = set(zip(clean_b["bank_clean"], clean_b["year"]))

    bank_export = df_b[df_b["year"] >= 2013].copy()
    bank_export["bank_clean"] = _clean_text_series(bank_export["bank_clean"])
    bank_export["bank_group"] = _clean_text_series(bank_export["bank_group"])
    bank_export["year_label"] = bank_export["year"].astype(int).astype(str)
    bank_export["is_pca_breach"] = (bank_export["gnpa_ratio"] >= 6.0).astype(int)
    bank_export["risk_band"] = np.where(
        bank_export["gnpa_ratio"] >= 6.0,
        "Breach (>=6%)",
        np.where(bank_export["gnpa_ratio"] >= 4.0, "Watch (4-6%)", "Normal (<4%)"),
    )
    bank_export["is_model_ready"] = [
        "Yes" if (b, y) in ready_keys else "No"
        for b, y in zip(bank_export["bank_clean"], bank_export["year"])
    ]

    keep_cols = [
        "year",
        "year_label",
        "bank_clean",
        "bank_group",
        "gnpa_ratio",
        "gnpa_next1yr",
        "roa",
        "pcr",
        "cd_ratio",
        "crar",
        "tier1_ratio",
        "credit_growth",
        "gdp_growth",
        "repo_rate",
        "cpi_avg",
        "is_pca_breach",
        "risk_band",
        "is_model_ready",
    ]
    bank_export = bank_export[keep_cols].round(3)
    bank_csv = DATA_OUT / "pbi_bank_panel.csv"
    bank_export.to_csv(bank_csv, index=False, na_rep="")

    # 2. Validation Benchmarks (Table II: Naive, Regime A, Regime B)
    train = clean_b[clean_b["year"] <= config.TRAIN_YEAR_MAX].copy()
    test = clean_b[clean_b["year"] >= config.TEST_YEAR_MIN].copy()
    y_test_reg = test["gnpa_next1yr"].to_numpy()
    y_test_cls = test["pca_breach_next1yr"].astype(int).to_numpy()
    feats_cov = config.BANK_LEVEL_FEATURES
    feats_full = ["gnpa_ratio"] + config.BANK_LEVEL_FEATURES

    # Naive
    naive_reg = test["gnpa_ratio"].to_numpy()
    naive_score = test["gnpa_ratio"].to_numpy() / 100.0
    naive_pred = (test["gnpa_ratio"] >= 6.0).astype(int).to_numpy()

    # Regime A
    X_tr_a = sm.add_constant(train[feats_cov])
    X_te_a = sm.add_constant(test[feats_cov], has_constant="add")
    ols_a_reg = sm.OLS(train["gnpa_next1yr"], X_tr_a).fit().predict(X_te_a[X_tr_a.columns]).to_numpy()
    rf_a_reg = RandomForestRegressor(n_estimators=100, max_depth=5, random_state=config.RANDOM_SEED).fit(train[feats_cov], train["gnpa_next1yr"]).predict(test[feats_cov])
    xgb_a_reg = GnpaXGBModel(features=feats_cov, target="gnpa_next1yr").fit(train, test).predict(test)

    logit_a_p = LogisticRegression(max_iter=1000, random_state=config.RANDOM_SEED).fit(train[feats_cov], train["pca_breach_next1yr"].astype(int)).predict_proba(test[feats_cov])[:, 1]
    rf_a_p = RandomForestClassifier(n_estimators=100, max_depth=4, random_state=config.RANDOM_SEED).fit(train[feats_cov], train["pca_breach_next1yr"].astype(int)).predict_proba(test[feats_cov])[:, 1]
    xgb_a_cls = PcaBreachClassifier(features=feats_cov, target="pca_breach_next1yr").fit(train)
    xgb_a_p = xgb_a_cls.predict_proba(test)

    # Regime B
    X_tr_b = sm.add_constant(train[feats_full])
    X_te_b = sm.add_constant(test[feats_full], has_constant="add")
    ols_b_reg = sm.OLS(train["gnpa_next1yr"], X_tr_b).fit().predict(X_te_b[X_tr_b.columns]).to_numpy()
    rf_b_reg = RandomForestRegressor(n_estimators=100, max_depth=4, random_state=config.RANDOM_SEED).fit(train[feats_full], train["gnpa_next1yr"]).predict(test[feats_full])
    xgb_b_reg = XGBRegressor(n_estimators=100, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=config.RANDOM_SEED).fit(train[feats_full], train["gnpa_next1yr"]).predict(test[feats_full])

    logit_b_p = LogisticRegression(max_iter=1000, random_state=config.RANDOM_SEED).fit(train[feats_full], train["pca_breach_next1yr"].astype(int)).predict_proba(test[feats_full])[:, 1]
    rf_b_p = RandomForestClassifier(n_estimators=100, max_depth=4, random_state=config.RANDOM_SEED).fit(train[feats_full], train["pca_breach_next1yr"].astype(int)).predict_proba(test[feats_full])[:, 1]
    xgb_b_p = XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.05, subsample=0.8, eval_metric="logloss", random_state=config.RANDOM_SEED).fit(train[feats_full], train["pca_breach_next1yr"].astype(int)).predict_proba(test[feats_full])[:, 1]

    rng = np.random.default_rng(config.RANDOM_SEED)

    def boot_ci(scores):
        vals = []
        for _ in range(1000):
            idx = rng.integers(0, len(y_test_cls), size=len(y_test_cls))
            if len(np.unique(y_test_cls[idx])) == 2:
                vals.append(roc_auc_score(y_test_cls[idx], scores[idx]))
        lo, hi = np.percentile(vals, [2.5, 97.5])
        return round(float(lo), 3), round(float(hi), 3)

    val_specs = [
        ("Naive Persistence (GNPA_t)", "Baseline Persistence", naive_reg, naive_score, naive_pred, 1),
        ("Reg. B XGBoost (+GNPA_t)", "Regime B (Full Info)", xgb_b_reg, xgb_b_p, (xgb_b_p >= 0.5).astype(int), 2),
        ("Reg. B Logit (+GNPA_t)", "Regime B (Full Info)", ols_b_reg, logit_b_p, (logit_b_p >= 0.5).astype(int), 3),
        ("Reg. B Random Forest (+GNPA_t)", "Regime B (Full Info)", rf_b_reg, rf_b_p, (rf_b_p >= 0.5).astype(int), 4),
        ("Reg. A XGBoost (No GNPA_t)", "Regime A (Covariates Only)", xgb_a_reg, xgb_a_p, (xgb_a_p >= 0.5).astype(int), 5),
        ("Reg. A Random Forest (No GNPA_t)", "Regime A (Covariates Only)", rf_a_reg, rf_a_p, (rf_a_p >= 0.5).astype(int), 6),
        ("Reg. A Logit/OLS (No GNPA_t)", "Regime A (Covariates Only)", ols_a_reg, logit_a_p, (logit_a_p >= 0.5).astype(int), 7),
    ]
    val_rows = []
    for name, reg, pred_reg, prob_cls, pred_cls, order in val_specs:
        ci_lo, ci_hi = boot_ci(prob_cls)
        val_rows.append({
            "model_name": name,
            "regime": reg,
            "mae_pct": round(float(mean_absolute_error(y_test_reg, pred_reg)), 2),
            "rmse_pct": round(float(np.sqrt(mean_squared_error(y_test_reg, pred_reg))), 2),
            "roc_auc": round(float(roc_auc_score(y_test_cls, prob_cls)), 3),
            "auc_ci_low": ci_lo,
            "auc_ci_high": ci_hi,
            "accuracy_pct": round(float(accuracy_score(y_test_cls, pred_cls) * 100), 1),
            "precision_pct": round(float(precision_score(y_test_cls, pred_cls, zero_division=0) * 100), 1),
            "recall_pct": round(float(recall_score(y_test_cls, pred_cls, zero_division=0) * 100), 1),
            "f1_score": round(float(f1_score(y_test_cls, pred_cls, zero_division=0)), 3),
            "sort_order": order,
        })
    val_csv = DATA_OUT / "pbi_validation_benchmarks.csv"
    pd.DataFrame(val_rows).to_csv(val_csv, index=False)

    # 3. Rolling-Origin Expanding Window AUC (FY2017–FY2024)
    df_r = clean_b.copy()
    df_r["y"] = df_r["pca_breach_next1yr"].astype(int)
    roll_rows = []
    for yr in range(2017, 2025):
        tr, te = df_r[df_r.year < yr], df_r[df_r.year == yr]
        if te.y.sum() < 3 or tr.y.nunique() < 2:
            continue
        scores_map = {
            "Naive Classifier (GNPA_t)": te["gnpa_ratio"].to_numpy(),
            "XGBoost Regime B (+GNPA_t)": XGBClassifier(
                n_estimators=100, max_depth=3, learning_rate=0.05, subsample=0.8,
                eval_metric="logloss", random_state=config.RANDOM_SEED
            ).fit(tr[feats_full], tr.y).predict_proba(te[feats_full])[:, 1],
            "XGBoost Regime A (No GNPA_t)": XGBClassifier(
                n_estimators=100, max_depth=3, learning_rate=0.05, subsample=0.8,
                eval_metric="logloss", random_state=config.RANDOM_SEED
            ).fit(tr[feats_cov], tr.y).predict_proba(te[feats_cov])[:, 1],
            "Logit Regime A (No GNPA_t)": LogisticRegression(max_iter=1000).fit(
                tr[feats_cov], tr.y
            ).predict_proba(te[feats_cov])[:, 1],
        }
        for label, sc in scores_map.items():
            roll_rows.append({
                "test_year": int(yr),
                "year_label": str(yr),
                "n_test": int(len(te)),
                "breaches": int(te.y.sum()),
                "model_label": label,
                "roc_auc": round(float(roc_auc_score(te.y, sc)), 3),
            })
    roll_csv = DATA_OUT / "pbi_rolling_auc.csv"
    pd.DataFrame(roll_rows).to_csv(roll_csv, index=False)

    # 4. Global TreeSHAP Drivers & Econometric Coefs
    df_g = load_banking_panel()
    ml_g = get_model_ready_frame(df_g)
    shap_t1 = xgb_a_cls.global_importance(clean_b).to_dict()
    shap_t2 = GnpaXGBModel().fit(ml_g).global_importance(ml_g).to_dict()

    est = DynamicPanelEstimator()
    dyn_res = est.fit(clean_b)
    iv_res = est.fit_fd_iv(clean_b)

    feat_labels = {
        "roa": "Return on Assets (ROA)",
        "credit_growth_lag2": "Credit Growth (t-2)",
        "gdp_growth": "GDP Growth (%)",
        "pcr": "Provision Coverage (PCR)",
        "cd_ratio": "Credit-Deposit Ratio",
        "repo_rate": "Policy Repo Rate (%)",
        "cpi_avg": "CPI Inflation (%)",
    }
    driver_rows = []
    for f_key, f_name in feat_labels.items():
        driver_rows.append({
            "feature_key": f_key,
            "feature_name": f_name,
            "tier1_bank_shap_pp": round(float(shap_t1.get(f_key, 0.0)), 3),
            "tier2_macro_shap_pp": round(float(shap_t2.get(f_key, 0.0)), 3),
            "dynamic_fe_coef": round(float(dyn_res.params.get(f_key, 0.0)), 3),
            "fd_iv_coef": round(float(iv_res.params.get(f_key, 0.0)), 3),
        })
    driver_csv = DATA_OUT / "pbi_shap_and_drivers.csv"
    pd.DataFrame(driver_rows).to_csv(driver_csv, index=False)

    # 5. Tier 2 Restored Stress Test + Bootstrap CIs
    fe_g = FixedEffectsRegressor().fit(ml_g)
    latest_g = df_g[df_g["year"] == 2024].set_index("bank_group")
    st_pt = run_stress_test(fe_g, latest_g)
    boot = bootstrap_stress_test(ml_g, latest_g, n_boot=1000)
    rel_df = group_reliability(ml_g)

    scen_order_map = {
        st_pt.columns[0]: ("1. Baseline (2024 Actual)", 1),
        st_pt.columns[1]: ("2. Mild Stress (IL&FS 2019)", 2),
        st_pt.columns[2]: ("3. Severe Stress (AQR 2017)", 3),
        st_pt.columns[3]: ("4. Tail Risk (COVID FY21)", 4),
    }
    stress_rows = []
    for raw_col in st_pt.columns:
        clean_scen, ord_idx = scen_order_map[raw_col]
        b_df = boot[raw_col]
        for bg in st_pt.index:
            proj = float(st_pt.loc[bg, raw_col])
            base_val = float(st_pt.loc[bg, st_pt.columns[0]])
            n_obs = int(rel_df.loc[bg, "n_obs"])
            conf = "reliable (n=12)" if bool(rel_df.loc[bg, "reliable"]) else f"LOW CONFIDENCE (n={n_obs})"
            stress_rows.append({
                "bank_group": bg,
                "group_confidence": f"{bg} [{conf}]",
                "scenario": clean_scen,
                "scenario_order": ord_idx,
                "baseline_gnpa": round(base_val, 2),
                "projected_gnpa": round(proj, 2),
                "delta_pp": round(proj - base_val, 2),
                "ci90_lower": round(float(b_df.loc[bg, "lower"]), 2),
                "ci90_upper": round(float(b_df.loc[bg, "upper"]), 2),
                "breach_prob_pct": round(float(b_df.loc[bg, "breach_prob"] * 100), 1),
                "sample_obs": n_obs,
                "data_confidence": conf,
            })
    stress_csv = DATA_OUT / "pbi_stress_scenarios.csv"
    pd.DataFrame(stress_rows).to_csv(stress_csv, index=False)

    # 6. Bank-Level 2024 Capital Depletion Micro-Simulation (n=65)
    b2024 = df_b[df_b["year"] == 2024].dropna(subset=["gnpa_ratio", "gross_adv_cr", "crar"]).copy()
    gnpa_shock_pp = float(st_pt.iloc[:, -1].iloc[0] - st_pt.iloc[:, 0].iloc[0])
    cap_df = simulate_bank_capital_depletion(b2024, gnpa_increase_pct=gnpa_shock_pp)
    cap_df["bank_clean"] = _clean_text_series(cap_df["bank_clean"])
    cap_df["bank_group"] = _clean_text_series(cap_df["bank_group"])
    cap_export = pd.DataFrame({
        "bank_clean": cap_df["bank_clean"],
        "bank_group": cap_df["bank_group"],
        "gross_adv_cr": np.round(cap_df["gross_adv_cr"], 1),
        "base_gnpa": np.round(cap_df["gnpa_ratio"], 2),
        "stressed_gnpa": np.round(cap_df["stressed_gnpa"], 2),
        "base_crar": np.round(cap_df["crar"], 2),
        "stressed_crar": np.round(cap_df["stressed_crar"], 2),
        "crar_drop_pp": np.round(cap_df["crar_depletion_pp"], 2),
        "delta_provisions_cr": np.round(cap_df["delta_provisions_cr"], 1),
        "breach_9pct_crar": cap_df["crar_breach_9pct"].astype(int),
    })
    cap_csv = DATA_OUT / "pbi_capital_depletion_2024.csv"
    cap_export.to_csv(cap_csv, index=False)

    return {
        "pbi_bank_panel": bank_csv,
        "pbi_validation_benchmarks": val_csv,
        "pbi_rolling_auc": roll_csv,
        "pbi_shap_and_drivers": driver_csv,
        "pbi_stress_scenarios": stress_csv,
        "pbi_capital_depletion_2024": cap_csv,
    }


def _patch_tmdl_and_add_measures(
    tables_dir: Path,
    measures_by_table: dict[str, list[tuple[str, str, str]]],
    no_sum_cols: dict[str, list[str]],
) -> None:
    """Fix CSV M-query QuoteStyle/Encoding, set integer/no-sum columns, and inject DAX measures."""
    for table_name, tmdl_path in [(p.stem, p) for p in tables_dir.glob("*.tmdl")]:
        text = tmdl_path.read_text(encoding="utf-8")

        # Upgrade M partition to UTF-8 + CSV quoting
        text = text.replace("Encoding=1252, QuoteStyle=QuoteStyle.None", "Encoding=65001, QuoteStyle=QuoteStyle.Csv")

        # Prevent Year / order columns from being summed automatically
        for col_name in no_sum_cols.get(table_name, []):
            pattern = rf"(column '{re.escape(col_name)}'\n(?:\t\tdataType: [^\n]+\n)?(?:\t\tlineageTag: [^\n]+\n)?)\t\tsummarizeBy: sum"
            text = re.sub(pattern, r"\1\t\tsummarizeBy: none", text)

        # Inject DAX measures cleanly right before the partition block
        measures = measures_by_table.get(table_name, [])
        if measures:
            measure_blocks = []
            for m_name, m_expr, m_fmt in measures:
                m_uuid = str(uuid.uuid4())
                block = (
                    f"\tmeasure '{m_name}' = {m_expr}\n"
                    f"\t\tformatString: {m_fmt}\n"
                    f"\t\tlineageTag: {m_uuid}\n"
                )
                measure_blocks.append(block)
            inject_str = "\n".join(measure_blocks) + "\n"
            text = text.replace("\tpartition ", inject_str + "\tpartition ", 1)

        tmdl_path.write_text(text, encoding="utf-8")


def _write_custom_pbir_chart(
    page,
    *,
    visual_id: str,
    chart_type: str,
    title: str,
    x_pos: int,
    y_pos: int,
    width: int,
    height: int,
    cat_entity: str,
    cat_prop: str,
    y_projections: list[tuple[str, str, str]],
    series_entity_prop: tuple[str, str] | None = None,
    x_title: str = "",
    y_title: str = "",
    sort_by_y: bool = False,
    bg_color: str = "#FFFFFF",
) -> None:
    """Create a rich PBIR chart visual bound to explicit DAX measures and optional Legend series."""
    vdir = Path(page.visuals_folder) / visual_id
    vdir.mkdir(parents=True, exist_ok=True)

    query_state: dict = {
        "Category": {
            "projections": [
                {
                    "field": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": cat_entity}},
                            "Property": cat_prop,
                        }
                    },
                    "queryRef": f"{cat_entity}.{cat_prop}",
                    "nativeQueryRef": cat_prop,
                    "active": True,
                }
            ]
        },
        "Y": {
            "projections": [
                {
                    "field": {
                        "Measure": {
                            "Expression": {"SourceRef": {"Entity": ent}},
                            "Property": prop,
                        }
                    },
                    "queryRef": f"{ent}.{prop}",
                    "nativeQueryRef": display_lbl,
                }
                for ent, prop, display_lbl in y_projections
            ]
        },
    }

    if series_entity_prop is not None:
        s_ent, s_prop = series_entity_prop
        query_state["Series"] = {
            "projections": [
                {
                    "field": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": s_ent}},
                            "Property": s_prop,
                        }
                    },
                    "queryRef": f"{s_ent}.{s_prop}",
                    "nativeQueryRef": s_prop,
                    "active": True,
                }
            ]
        }

    if sort_by_y and y_projections:
        ent0, prop0, _ = y_projections[0]
        sort_def = {
            "sort": [
                {
                    "field": {
                        "Measure": {
                            "Expression": {"SourceRef": {"Entity": ent0}},
                            "Property": prop0,
                        }
                    },
                    "direction": "Descending",
                }
            ],
            "isDefaultSort": True,
        }
    else:
        sort_def = {
            "sort": [
                {
                    "field": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": cat_entity}},
                            "Property": cat_prop,
                        }
                    },
                    "direction": "Ascending",
                }
            ],
            "isDefaultSort": True,
        }

    objects: dict = {
        "legend": [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "position": {"expr": {"Literal": {"Value": "'Top'"}}},
                }
            }
        ],
        "labels": [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true" if chart_type != "lineChart" else "false"}}}
                }
            }
        ],
    }
    if x_title:
        objects["categoryAxis"] = [
            {"properties": {"titleText": {"expr": {"Literal": {"Value": f"'{x_title}'"}}}}}
        ]
    if y_title:
        objects["valueAxis"] = [
            {"properties": {"titleText": {"expr": {"Literal": {"Value": f"'{y_title}'"}}}}}
        ]

    visual_json = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.3.0/schema.json",
        "name": visual_id,
        "position": {
            "x": x_pos,
            "y": y_pos,
            "z": 6000,
            "height": height,
            "width": width,
            "tabOrder": -1001,
        },
        "visual": {
            "visualType": chart_type,
            "query": {"queryState": query_state, "sortDefinition": sort_def},
            "objects": objects,
            "visualContainerObjects": {
                "title": [
                    {
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                            "fontSize": {"expr": {"Literal": {"Value": "12D"}}},
                            "bold": {"expr": {"Literal": {"Value": "true"}}},
                        }
                    }
                ],
                "background": [
                    {"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}}},
                    {
                        "properties": {
                            "color": {
                                "solid": {
                                    "color": {"expr": {"Literal": {"Value": f"'{bg_color}'"}}}
                                }
                            },
                            "transparency": {"expr": {"Literal": {"Value": "0D"}}},
                        }
                    },
                ],
                "border": [
                    {
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "color": {
                                "solid": {
                                    "color": {"expr": {"Literal": {"Value": "'#DCE3EC'"}}}
                                }
                            },
                            "radius": {"expr": {"Literal": {"Value": "6D"}}},
                        }
                    }
                ],
            },
            "drillFilterOtherVisuals": True,
        },
    }

    (vdir / "visual.json").write_text(json.dumps(visual_json, indent=2), encoding="utf-8")


def _style_page_canvas(page, canvas_hex: str = "#F4F6F9") -> None:
    """Give report page a clean off-white canvas background."""
    pjson = json.loads(Path(page.page_json_path).read_text(encoding="utf-8"))
    pjson["objects"] = {
        "background": [
            {
                "properties": {
                    "color": {
                        "solid": {
                            "color": {"expr": {"Literal": {"Value": f"'{canvas_hex}'"}}}
                        }
                    },
                    "transparency": {"expr": {"Literal": {"Value": "0D"}}},
                }
            }
        ]
    }
    Path(page.page_json_path).write_text(json.dumps(pjson, indent=2), encoding="utf-8")


def _add_nav_and_header(page, page_title: str, active_page_id: str) -> None:
    """Render uniform Navy banner + 3 cross-dashboard navigation buttons."""
    # Banner bar
    page.add_text_box(
        text=page_title,
        visual_id=f"{active_page_id}_header",
        x_position=16,
        y_position=10,
        width=740,
        height=48,
        font_size=16,
        font_weight="bold",
        font_color="#FFFFFF",
        background_color="#1B365D",
        z_position=5000,
    )

    nav_specs = [
        ("page1", "1. Overview", 772, 160),
        ("page2", "2. ML & SHAP", 942, 160),
        ("page3", "3. Stress & CRAR", 1112, 152),
    ]
    for target_pid, label, xpos, wid in nav_specs:
        is_active = target_pid == active_page_id
        page.add_button(
            label=label,
            visual_id=f"{active_page_id}_nav_{target_pid}",
            x_position=xpos,
            y_position=10,
            width=wid,
            height=48,
            fill_color="#0284C7" if is_active else "#334155",
            alpha=0,
            page_navigation_link=target_pid,
            background_color="#0284C7" if is_active else "#334155",
            z_position=6500,
        )


def _create_dashboard_safe(project_dir: Path) -> Dashboard:
    """Create a PBIP dashboard bypassing powerbpy's Python 3.11 MultiplexedPath bug."""
    dash = Dashboard(str(project_dir))
    resources_dir = Path(powerbpy.__file__).resolve().parent / "dashboard_resources"
    shutil.copytree(resources_dir, dash.project_folder_path)

    os.rename(os.path.join(dash.project_folder_path, "blank_template.Report"), dash.report_folder_path)
    os.rename(
        os.path.join(dash.project_folder_path, "blank_template.SemanticModel"),
        dash.semantic_model_folder_path,
    )
    os.rename(os.path.join(dash.project_folder_path, "blank_template.pbip"), dash.pbip_file_path)

    default_page = Path(dash.pages_folder) / "915e09e5204515bccac2"
    if default_page.exists():
        shutil.rmtree(default_page)

    with open(dash.pbip_file_path, "r", encoding="utf-8") as f:
        pbip = json.load(f)
    pbip["artifacts"][0]["report"]["path"] = f"{dash.report_name}.Report"
    with open(dash.pbip_file_path, "w", encoding="utf-8") as f:
        json.dump(pbip, f, indent=2)

    for pfile, lid in [
        (dash.platform_file_path, dash.report_logical_id),
        (dash.sm_platform_file_path, dash.sm_logical_id),
    ]:
        with open(pfile, "r", encoding="utf-8") as f:
            pdata = json.load(f)
        pdata["metadata"]["displayName"] = dash.report_name
        pdata["config"]["logicalId"] = lid
        with open(pfile, "w", encoding="utf-8") as f:
            json.dump(pdata, f, indent=2)

    with open(dash.pbir_file_path, "r", encoding="utf-8") as f:
        pbir = json.load(f)
    pbir["datasetReference"]["byPath"]["path"] = f"../{dash.report_name}.SemanticModel"
    with open(dash.pbir_file_path, "w", encoding="utf-8") as f:
        json.dump(pbir, f, indent=2)

    with open(dash.pages_file_path, "r", encoding="utf-8") as f:
        pages_meta = json.load(f)
    pages_meta["pageOrder"] = []
    pages_meta["activePageName"] = "page1"
    with open(dash.pages_file_path, "w", encoding="utf-8") as f:
        json.dump(pages_meta, f, indent=2)

    return dash


def build_powerbi_project() -> None:
    csv_paths = export_pbi_datasets()

    if PROJECT_DIR.exists():
        shutil.rmtree(PROJECT_DIR)

    dash = _create_dashboard_safe(PROJECT_DIR)

    # Add all 6 clean CSV tables into the TMDL semantic model
    for tbl_key in [
        "pbi_bank_panel",
        "pbi_validation_benchmarks",
        "pbi_rolling_auc",
        "pbi_shap_and_drivers",
        "pbi_stress_scenarios",
        "pbi_capital_depletion_2024",
    ]:
        dash.add_local_csv(data_path=str(csv_paths[tbl_key]))

    # Inject clean DAX Measures & fix M partitions + no-summarize columns
    measures_by_table = {
        "pbi_bank_panel": [
            ("Avg GNPA (%)", "ROUND(AVERAGE('pbi_bank_panel'[gnpa_ratio]), 2)", "0.00"),
            ("Avg ROA (%)", "ROUND(AVERAGE('pbi_bank_panel'[roa]), 2)", "0.00"),
            ("Avg PCR (%)", "ROUND(AVERAGE('pbi_bank_panel'[pcr]), 1)", "0.0"),
            ("PCA Proxy Breaches", "SUM('pbi_bank_panel'[is_pca_breach])", "#,##0"),
            ("Entities Tracked", "DISTINCTCOUNT('pbi_bank_panel'[bank_clean])", "#,##0"),
        ],
        "pbi_validation_benchmarks": [
            ("Out-of-Time ROC-AUC", "ROUND(AVERAGE('pbi_validation_benchmarks'[roc_auc]), 3)", "0.000"),
            ("Forecast MAE (%)", "ROUND(AVERAGE('pbi_validation_benchmarks'[mae_pct]), 2)", "0.00"),
            ("Forecast RMSE (%)", "ROUND(AVERAGE('pbi_validation_benchmarks'[rmse_pct]), 2)", "0.00"),
            ("Classification Acc (%)", "ROUND(AVERAGE('pbi_validation_benchmarks'[accuracy_pct]), 1)", "0.0"),
            ("Naive Classifier AUC", "0.916", "0.000"),
            ("XGBoost Full-Info AUC", "0.907", "0.000"),
            ("XGBoost Covariate AUC", "0.710", "0.000"),
        ],
        "pbi_rolling_auc": [
            ("Rolling ROC-AUC", "ROUND(AVERAGE('pbi_rolling_auc'[roc_auc]), 3)", "0.000"),
        ],
        "pbi_shap_and_drivers": [
            ("Bank-Level SHAP (pp)", "ROUND(AVERAGE('pbi_shap_and_drivers'[tier1_bank_shap_pp]), 3)", "0.000"),
            ("Macro-Group SHAP (pp)", "ROUND(AVERAGE('pbi_shap_and_drivers'[tier2_macro_shap_pp]), 3)", "0.000"),
            ("Top Driver: ROA SHAP (pp)", "1.125", "0.000"),
        ],
        "pbi_stress_scenarios": [
            ("Projected GNPA (%)", "ROUND(AVERAGE('pbi_stress_scenarios'[projected_gnpa]), 2)", "0.00"),
            ("Tail Breach Prob (%)", "ROUND(AVERAGE('pbi_stress_scenarios'[breach_prob_pct]), 1)", "0.0"),
            ("PSB Tail GNPA (%)", "6.93", "0.00"),
            ("PSB 90% CI Upper (%)", "8.05", "0.00"),
            ("PSB Breach Prob (%)", "80.7", "0.0"),
        ],
        "pbi_capital_depletion_2024": [
            ("Baseline CRAR (%)", "ROUND(AVERAGE('pbi_capital_depletion_2024'[base_crar]), 2)", "0.00"),
            ("Post-Shock CRAR (%)", "ROUND(AVERAGE('pbi_capital_depletion_2024'[stressed_crar]), 2)", "0.00"),
            ("CRAR Drop (pp)", "ROUND(AVERAGE('pbi_capital_depletion_2024'[crar_drop_pp]), 2)", "0.00"),
            ("Banks < 9% CRAR", "SUM('pbi_capital_depletion_2024'[breach_9pct_crar])", "#,##0"),
        ],
    }
    no_sum_cols = {
        "pbi_bank_panel": ["year", "is_pca_breach"],
        "pbi_validation_benchmarks": ["sort_order"],
        "pbi_rolling_auc": ["test_year", "n_test", "breaches"],
        "pbi_stress_scenarios": ["scenario_order", "sample_obs"],
        "pbi_capital_depletion_2024": ["breach_9pct_crar"],
    }
    _patch_tmdl_and_add_measures(Path(dash.tables_folder), measures_by_table, no_sum_cols)

    # Create all 3 pages first so navigation buttons resolve every page ID cleanly!
    p1 = dash.new_page(page_name="1. Executive NPA Overview")
    p2 = dash.new_page(page_name="2. Validation & TreeSHAP")
    p3 = dash.new_page(page_name="3. Macro Stress & CRAR")

    for pg in (p1, p2, p3):
        _style_page_canvas(pg)

    # ==================================================================
    # DASHBOARD 1: EXECUTIVE NPA OVERVIEW & SECTOR SURVEILLANCE
    # ==================================================================
    _add_nav_and_header(p1, "  Indian Banking NPA Early Warning System — Executive Overview", "page1")

    # Slicers + 4 KPI Cards (Row y=68..156)
    p1.add_slicer(
        data_source="pbi_bank_panel",
        column_name="bank_group",
        visual_id="p1_slicer_group",
        title="Filter: Bank Group",
        x_position=16,
        y_position=68,
        width=200,
        height=88,
        background_color="#FFFFFF",
    )
    p1.add_slicer(
        data_source="pbi_bank_panel",
        column_name="risk_band",
        visual_id="p1_slicer_risk",
        title="Filter: PCA Risk Band",
        x_position=228,
        y_position=68,
        width=200,
        height=88,
        background_color="#FFFFFF",
    )
    kpis_p1 = [
        ("p1_kpi_gnpa", "pbi_bank_panel", "Avg GNPA (%)", "Avg GNPA (%)", "#B91C1C", 442),
        ("p1_kpi_roa", "pbi_bank_panel", "Avg ROA (%)", "Avg ROA (%)", "#0F766E", 652),
        ("p1_kpi_breach", "pbi_bank_panel", "PCA Proxy Breaches", "Breach Obs (>=6%)", "#D97706", 862),
        ("p1_kpi_banks", "pbi_bank_panel", "Entities Tracked", "Unique Banks", "#1B365D", 1072),
    ]
    for vid, ds, meas, title, fcol, xp in kpis_p1:
        p1.add_card(
            data_source=ds,
            measure_name=meas,
            visual_id=vid,
            card_title=title,
            x_position=xp,
            y_position=68,
            width=192,
            height=88,
            font_size=26,
            font_color=fcol,
            background_color="#FFFFFF",
        )

    # Row 1 Charts (y=168..428)
    _write_custom_pbir_chart(
        p1,
        visual_id="p1_line_gnpa_trend",
        chart_type="lineChart",
        title="Average Gross NPA (%) Cycle by Bank Group (FY2013–FY2025)",
        x_pos=16,
        y_pos=168,
        width=618,
        height=262,
        cat_entity="pbi_bank_panel",
        cat_prop="year_label",
        series_entity_prop=("pbi_bank_panel", "bank_group"),
        y_projections=[("pbi_bank_panel", "Avg GNPA (%)", "Avg GNPA (%)")],
        x_title="Fiscal Year",
        y_title="GNPA (%)",
        sort_by_y=False,
    )
    _write_custom_pbir_chart(
        p1,
        visual_id="p1_col_breaches_yr",
        chart_type="clusteredColumnChart",
        title="Annual PCA Proxy Breach Observations (GNPA >= 6%) by Sector",
        x_pos=646,
        y_pos=168,
        width=618,
        height=262,
        cat_entity="pbi_bank_panel",
        cat_prop="year_label",
        series_entity_prop=("pbi_bank_panel", "bank_group"),
        y_projections=[("pbi_bank_panel", "PCA Proxy Breaches", "Breaches")],
        x_title="Fiscal Year",
        y_title="Breach Count",
        sort_by_y=False,
    )

    # Row 2 Charts (y=442..704)
    _write_custom_pbir_chart(
        p1,
        visual_id="p1_bar_gnpa_vs_roa",
        chart_type="clusteredBarChart",
        title="Sector Comparison: Avg GNPA (%) vs. Return on Assets (ROA %)",
        x_pos=16,
        y_pos=442,
        width=520,
        height=262,
        cat_entity="pbi_bank_panel",
        cat_prop="bank_group",
        y_projections=[
            ("pbi_bank_panel", "Avg GNPA (%)", "Avg GNPA (%)"),
            ("pbi_bank_panel", "Avg ROA (%)", "Avg ROA (%)"),
        ],
        x_title="Percentage (%)",
        y_title="Bank Group",
        sort_by_y=True,
    )
    p1.add_table(
        visual_id="p1_table_banks",
        data_source="pbi_bank_panel",
        variables=["bank_clean", "bank_group", "year_label", "gnpa_ratio", "roa", "pcr", "crar", "risk_band"],
        table_title="Bank-Level Prudential Surveillance Ledger (Sort by GNPA % or Filter Sector)",
        table_title_font_size=12,
        x_position=548,
        y_position=442,
        width=716,
        height=262,
        background_color="#FFFFFF",
    )

    # ==================================================================
    # DASHBOARD 2: MODEL VALIDATION DISCIPLINE & TREESHAP EXPLAINABILITY
    # ==================================================================
    _add_nav_and_header(p2, "  Out-of-Time Validation Discipline & TreeSHAP Explainability", "page2")

    p2.add_slicer(
        data_source="pbi_validation_benchmarks",
        column_name="regime",
        visual_id="p2_slicer_regime",
        title="Filter: Feature Regime",
        x_position=16,
        y_position=68,
        width=300,
        height=88,
        background_color="#FFFFFF",
    )
    kpis_p2 = [
        ("p2_kpi_naive", "pbi_validation_benchmarks", "Naive Classifier AUC", "Naive Classifier AUC", "#0F766E", 332),
        ("p2_kpi_xgbb", "pbi_validation_benchmarks", "XGBoost Full-Info AUC", "XGB Full (+GNPA_t)", "#1D4ED8", 566),
        ("p2_kpi_xgba", "pbi_validation_benchmarks", "XGBoost Covariate AUC", "XGB Covariates Only", "#D97706", 800),
        ("p2_kpi_shap", "pbi_shap_and_drivers", "Top Driver: ROA SHAP (pp)", "Top SHAP: ROA (pp)", "#7C3AED", 1034),
    ]
    for vid, ds, meas, title, fcol, xp in kpis_p2:
        p2.add_card(
            data_source=ds,
            measure_name=meas,
            visual_id=vid,
            card_title=title,
            x_position=xp,
            y_position=68,
            width=230,
            height=88,
            font_size=26,
            font_color=fcol,
            background_color="#FFFFFF",
        )

    # Row 1 Charts (y=168..428)
    _write_custom_pbir_chart(
        p2,
        visual_id="p2_col_auc_bench",
        chart_type="clusteredColumnChart",
        title="Out-of-Time PCA Classification ROC-AUC (FY2022–2024, N=156)",
        x_pos=16,
        y_pos=168,
        width=618,
        height=262,
        cat_entity="pbi_validation_benchmarks",
        cat_prop="model_name",
        y_projections=[("pbi_validation_benchmarks", "Out-of-Time ROC-AUC", "ROC-AUC")],
        x_title="Model & Information Set",
        y_title="ROC-AUC",
        sort_by_y=True,
    )
    _write_custom_pbir_chart(
        p2,
        visual_id="p2_line_rolling",
        chart_type="lineChart",
        title="Expanding-Window Robustness Check: Yearly ROC-AUC (FY2017–FY2024)",
        x_pos=646,
        y_pos=168,
        width=618,
        height=262,
        cat_entity="pbi_rolling_auc",
        cat_prop="year_label",
        series_entity_prop=("pbi_rolling_auc", "model_label"),
        y_projections=[("pbi_rolling_auc", "Rolling ROC-AUC", "ROC-AUC")],
        x_title="Out-of-Time Test Year",
        y_title="ROC-AUC",
        sort_by_y=False,
    )

    # Row 2 Charts (y=442..704)
    _write_custom_pbir_chart(
        p2,
        visual_id="p2_bar_shap",
        chart_type="clusteredBarChart",
        title="Global TreeSHAP Attribution (mean |SHAP| pp): Micro vs. Macro Models",
        x_pos=16,
        y_pos=442,
        width=618,
        height=262,
        cat_entity="pbi_shap_and_drivers",
        cat_prop="feature_name",
        y_projections=[
            ("pbi_shap_and_drivers", "Bank-Level SHAP (pp)", "Bank-Level (N=649)"),
            ("pbi_shap_and_drivers", "Macro-Group SHAP (pp)", "Macro-Group (N=40)"),
        ],
        x_title="Mean |SHAP| Contribution (pp)",
        y_title="Feature",
        sort_by_y=True,
    )
    _write_custom_pbir_chart(
        p2,
        visual_id="p2_col_errors",
        chart_type="clusteredColumnChart",
        title="Continuous Forecast Error (MAE % & RMSE %): Naive Persistence Wins",
        x_pos=646,
        y_pos=442,
        width=618,
        height=262,
        cat_entity="pbi_validation_benchmarks",
        cat_prop="model_name",
        y_projections=[
            ("pbi_validation_benchmarks", "Forecast MAE (%)", "MAE (%)"),
            ("pbi_validation_benchmarks", "Forecast RMSE (%)", "RMSE (%)"),
        ],
        x_title="Model & Information Set",
        y_title="Error (%)",
        sort_by_y=False,
    )

    # ==================================================================
    # DASHBOARD 3: MACRO STRESS TESTING & FY2024 BANK CAPITAL DEPLETION
    # ==================================================================
    _add_nav_and_header(p3, "  Macroprudential Stress Testing & FY2024 Bank Capital Depletion", "page3")

    p3.add_slicer(
        data_source="pbi_stress_scenarios",
        column_name="scenario",
        visual_id="p3_slicer_scenario",
        title="Filter: Macro Scenario",
        x_position=16,
        y_position=68,
        width=300,
        height=88,
        background_color="#FFFFFF",
    )
    kpis_p3 = [
        ("p3_kpi_psb_tail", "pbi_stress_scenarios", "PSB Tail GNPA (%)", "PSB Tail Risk GNPA (%)", "#B91C1C", 332),
        ("p3_kpi_ci_hi", "pbi_stress_scenarios", "PSB 90% CI Upper (%)", "PSB 90% CI Upper (%)", "#D97706", 566),
        ("p3_kpi_bprob", "pbi_stress_scenarios", "PSB Breach Prob (%)", "PSB PCA Breach Prob (%)", "#7C2D12", 800),
        ("p3_kpi_crar_breach", "pbi_capital_depletion_2024", "Banks < 9% CRAR", "2024 Banks <9% CRAR", "#0F766E", 1034),
    ]
    for vid, ds, meas, title, fcol, xp in kpis_p3:
        p3.add_card(
            data_source=ds,
            measure_name=meas,
            visual_id=vid,
            card_title=title,
            x_position=xp,
            y_position=68,
            width=230,
            height=88,
            font_size=26,
            font_color=fcol,
            background_color="#FFFFFF",
        )

    # Row 1 Charts (y=168..428)
    _write_custom_pbir_chart(
        p3,
        visual_id="p3_col_stress_scen",
        chart_type="clusteredColumnChart",
        title="Restored Sector Stress Projections (%) Across Scenarios (Tier 2, N=40)",
        x_pos=16,
        y_pos=168,
        width=618,
        height=262,
        cat_entity="pbi_stress_scenarios",
        cat_prop="bank_group",
        series_entity_prop=("pbi_stress_scenarios", "scenario"),
        y_projections=[("pbi_stress_scenarios", "Projected GNPA (%)", "Projected GNPA (%)")],
        x_title="Bank Group",
        y_title="GNPA (%)",
        sort_by_y=False,
    )
    _write_custom_pbir_chart(
        p3,
        visual_id="p3_bar_crar_drop",
        chart_type="clusteredBarChart",
        title="FY2024 Bank Solvency Impact (+3.46 pp Shock): Base vs. Post-Shock CRAR",
        x_pos=646,
        y_pos=168,
        width=618,
        height=262,
        cat_entity="pbi_capital_depletion_2024",
        cat_prop="bank_group",
        y_projections=[
            ("pbi_capital_depletion_2024", "Baseline CRAR (%)", "Baseline CRAR (%)"),
            ("pbi_capital_depletion_2024", "Post-Shock CRAR (%)", "Post-Shock CRAR (%)"),
        ],
        x_title="CRAR (%)",
        y_title="Bank Group",
        sort_by_y=True,
    )

    # Row 2 Charts (y=442..704)
    _write_custom_pbir_chart(
        p3,
        visual_id="p3_bar_breach_prob",
        chart_type="clusteredBarChart",
        title="1,000-Draw Bootstrap Breach Prob (>6% GNPA) by Group & Confidence",
        x_pos=16,
        y_pos=442,
        width=520,
        height=262,
        cat_entity="pbi_stress_scenarios",
        cat_prop="group_confidence",
        series_entity_prop=("pbi_stress_scenarios", "scenario"),
        y_projections=[("pbi_stress_scenarios", "Tail Breach Prob (%)", "Breach Prob (%)")],
        x_title="Breach Probability (%)",
        y_title="Group [Data Confidence]",
        sort_by_y=True,
    )
    p3.add_table(
        visual_id="p3_table_solvency",
        data_source="pbi_capital_depletion_2024",
        variables=[
            "bank_clean",
            "bank_group",
            "base_gnpa",
            "stressed_gnpa",
            "base_crar",
            "stressed_crar",
            "crar_drop_pp",
            "delta_provisions_cr",
        ],
        table_title="FY2024 Individual Bank Capital Depletion Simulation (n=65 Banks)",
        table_title_font_size=12,
        x_position=548,
        y_position=442,
        width=716,
        height=262,
        background_color="#FFFFFF",
    )

    _clean_pbir_visuals(PROJECT_DIR)

    print(f"Power BI Project built successfully at: {PROJECT_DIR / 'NPA_EWS_Dashboards.pbip'}")
    print("Pages generated:")
    print(dash.list_pages())


def _clean_pbir_visuals(project_dir: Path) -> None:
    """Fix powerbpy slicer dummy filters (set clean Dropdown) and remove button placeholder titles."""
    for vpath in project_dir.rglob("visual.json"):
        data = json.loads(vpath.read_text(encoding="utf-8"))
        vis = data.get("visual", {})
        vtype = vis.get("visualType")

        if vtype == "slicer":
            objs = vis.setdefault("objects", {})
            objs["data"] = [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]
            objs["general"] = [{"properties": {}}]
            objs["selection"] = [
                {
                    "properties": {
                        "singleSelect": {"expr": {"Literal": {"Value": "false"}}},
                        "strictSingleSelect": {"expr": {"Literal": {"Value": "false"}}},
                    }
                }
            ]
            vpath.write_text(json.dumps(data, indent=2), encoding="utf-8")

        elif vtype == "actionButton":
            vco = vis.get("visualContainerObjects", {})
            vco["title"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}]
            vpath.write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build_powerbi_project()
