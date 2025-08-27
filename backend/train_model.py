# backend/train_model_cv.py
import json, math
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    roc_auc_score, average_precision_score, confusion_matrix,
    roc_curve
)

# --- Config (must match API FEATURE_ORDER) ---
FEATURE_ORDER = [
    "SWE_kPa","ALT","AST","Platelets","Albumin","Bilirubin",
    "Age","Sex","BMI","AlcoholDrinksPerWeek",
    "Diabetes","MetabolicSyndrome","Hypertension","Dyslipidemia",
    "Obesity","HBV","HCV","NAFLD","AlcoholUseDisorder"
]
TARGET = "AdvancedFibrosis"
CSV_PATH = "../data/patients.csv"     # put your CSV here
OUT_MODEL = "liver_fibrosis_model.pkl"
OUT_THRESH = "thresholds.json"

# --- Load ---
df = pd.read_csv(CSV_PATH)
X = df[FEATURE_ORDER].astype(float).values
y = df[TARGET].astype(int).values
n = len(y)
pos = y.sum()
neg = n - pos
print(f"Rows: {n}  Positives: {pos}  Negatives: {neg}")

# --- Choose folds safely for small data ---
k = 5
if n < 50 or pos < 5 or neg < 5:
    k = max(3, min(5, n))  # avoid impossible splits
    print(f"Small dataset detected → using {k}-fold CV")

pipe = Pipeline([
    ("scaler", StandardScaler()),
    ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))
])

# --- CV: OOF predictions ---
skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=42)
oof_pred = np.zeros(n, dtype=float)
fold_ix = 0
for tr_idx, va_idx in skf.split(X, y):
    fold_ix += 1
    X_tr, X_va = X[tr_idx], X[va_idx]
    y_tr, y_va = y[tr_idx], y[va_idx]

    pipe.fit(X_tr, y_tr)
    oof_pred[va_idx] = pipe.predict_proba(X_va)[:, 1]

# --- Metrics on OOF ---
auroc = roc_auc_score(y, oof_pred)
auprc = average_precision_score(y, oof_pred)
print(f"OOF AUROC={auroc:.3f}  AUPRC={auprc:.3f}")

# --- Threshold tuning: target high sensitivity (e.g., ≥0.90) ---
fpr, tpr, thr = roc_curve(y, oof_pred)
spec = 1 - fpr
best_thr = 0.5
best_spec = -1
for t, se, sp in zip(thr, tpr, spec):
    if se >= 0.90 and sp > best_spec:
        best_spec = sp
        best_thr = t
print(f"Chosen threshold (sens≥0.90): {best_thr:.3f}  specificity={best_spec:.3f}")

# Optional: set low/high for 3 buckets around this decision point
low_thr  = float(np.clip(best_thr * 0.7, 0.05, 0.5))
high_thr = float(np.clip(max(best_thr, 0.5), 0.5, 0.95))
print(f"Buckets: Low < {low_thr:.2f}, Intermediate, High ≥ {high_thr:.2f}")

# Confusion at chosen threshold (OOF)
y_hat = (oof_pred >= best_thr).astype(int)
tn, fp, fn, tp = confusion_matrix(y, y_hat).ravel()
sens = tp / (tp + fn + 1e-9)
spec_ = tn / (tn + fp + 1e-9)
print(f"OOF Sens={sens:.3f}  Spec={spec_:.3f}  TP={tp} FP={fp} FN={fn} TN={tn}")

# --- Refit on full data and save ---
pipe.fit(X, y)
joblib.dump(pipe, OUT_MODEL)
with open(OUT_THRESH, "w") as f:
    json.dump({"binary": float(best_thr), "low": low_thr, "high": high_thr}, f, indent=2)
print(f"Saved model → {OUT_MODEL}")
print(f"Saved thresholds → {OUT_THRESH}")
