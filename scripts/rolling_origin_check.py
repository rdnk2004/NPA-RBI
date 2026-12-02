"""Rolling-origin (expanding-window) robustness check for the NPA-EWS paper.
For each test year Y (features at Y, target at Y+1) models are trained on all rows with year < Y.
Compares: naive classifier (GNPA_t >= 6%), Regime A XGBoost (covariates only), Regime B XGBoost (+GNPA_t),
and Regime A / B logistic regression. Also reports seed variability of Regime A XGBoost on the paper's split.
Run from repo root:  python scripts/rolling_origin_check.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier
from npa_ews import config
from npa_ews.data import load_bank_level_panel, get_bank_level_model_ready

df = get_bank_level_model_ready(load_bank_level_panel(), features=config.BANK_LEVEL_FEATURES, target="gnpa_next1yr")
df = df.dropna(subset=["pca_breach_next1yr"]).copy(); df["y"] = df["pca_breach_next1yr"].astype(int)
fa = config.BANK_LEVEL_FEATURES; fb = ["gnpa_ratio"] + fa
def xgb(seed): return XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.05, subsample=0.8, eval_metric="logloss", random_state=seed)
def auc(y, s): return roc_auc_score(y, s) if len(set(y)) == 2 else np.nan

print("year | n_test | breaches | naive | XGB-A | XGB-B | Logit-A | Logit-B")
rows = []
for Y in range(2017, 2025):
    tr, te = df[df.year < Y], df[df.year == Y]
    if te.y.sum() < 3 or tr.y.nunique() < 2: continue
    r = dict(year=Y, n=len(te), pos=int(te.y.sum()), naive=auc(te.y, te.gnpa_ratio))
    r["xgbA"] = auc(te.y, xgb(config.RANDOM_SEED).fit(tr[fa], tr.y).predict_proba(te[fa])[:, 1])
    r["xgbB"] = auc(te.y, xgb(config.RANDOM_SEED).fit(tr[fb], tr.y).predict_proba(te[fb])[:, 1])
    r["logA"] = auc(te.y, LogisticRegression(max_iter=1000).fit(tr[fa], tr.y).predict_proba(te[fa])[:, 1])
    r["logB"] = auc(te.y, LogisticRegression(max_iter=1000).fit(tr[fb], tr.y).predict_proba(te[fb])[:, 1])
    rows.append(r)
    print(f"{Y} | {r['n']:4d} | {r['pos']:3d} | {r['naive']:.3f} | {r['xgbA']:.3f} | {r['xgbB']:.3f} | {r['logA']:.3f} | {r['logB']:.3f}")
R = pd.DataFrame(rows)
print("\nmean AUC across test years:", R[["naive","xgbA","xgbB","logA","logB"]].mean().round(3).to_dict())
print("years where naive >= XGB-B:", int((R.naive >= R.xgbB).sum()), "of", len(R), "| naive >= XGB-A:", int((R.naive >= R.xgbA).sum()), "of", len(R))

tr, te = df[df.year <= config.TRAIN_YEAR_MAX], df[df.year >= config.TEST_YEAR_MIN]
sa = [auc(te.y, xgb(s).fit(tr[fa], tr.y).predict_proba(te[fa])[:, 1]) for s in range(30)]
sb = [auc(te.y, xgb(s).fit(tr[fb], tr.y).predict_proba(te[fb])[:, 1]) for s in range(30)]
print(f"\nPaper split, 30 seeds: Regime A XGB AUC mean={np.mean(sa):.3f} sd={np.std(sa):.3f} range=[{min(sa):.3f},{max(sa):.3f}]")
print(f"Paper split, 30 seeds: Regime B XGB AUC mean={np.mean(sb):.3f} sd={np.std(sb):.3f} range=[{min(sb):.3f},{max(sb):.3f}]")
print(f"Naive classifier AUC on paper split: {auc(te.y, te.gnpa_ratio):.3f}")
