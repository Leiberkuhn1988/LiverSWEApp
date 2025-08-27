# backend/train_model_cv.py
import json
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix, roc_curve

FEATURE_ORDER = [
    "SWE_kPa","ALT","AST","Platelets","Albumin","Bilirubin",
    "Age","Sex","BMI","AlcoholDrinksPerWeek",
    "Diabetes","MetabolicSyndrome","Hypertension","Dyslipidemia",
    "Obesity","HBV","HCV","NAFLD","AlcoholUseDisorder"
]
TARGET = "AdvancedFibrosis"
CSV_PATH = "../data/patients.csv"
OUT_MODEL = "liver_fibrosis_model.pkl"
OUT_THRESH = "thresholds.json"

def to_float_array(df, cols):
    X = df[cols].apply(pd.to_numeric, errors="coerce")
    return X.values

def main():
    df = pd.read_csv(CSV_PATH)
    X = to_float_array(df, FEATURE_ORDER)
    y = pd.to_numeric(df[TARGET], errors="coerce").fillna(0).astype(int).values

    n = len(y); pos = int(y.sum()); neg = int(n - pos)
    print(f"Rows: {n} | Positives: {pos} | Negatives: {neg}")

    k = 5
    if n < 50 or pos < 5 or neg < 5:
        k = max(3, min(5, n))
        print(f"Small dataset detected → using {k}-fold CV")

    pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))
    ])

    skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=42)
    oof_pred = np.zeros(n, dtype=float)

    for fold, (tr, va) in enumerate(skf.split(X, y), 1):
        pipe.fit(X[tr], y[tr])
        oof_pred[va] = pipe.predict_proba(X[va])[:, 1]
        print(f"Fold {fold} done.")

    auroc = roc_auc_score(y, oof_pred)
    auprc = average_precision_score(y, oof_pred)
    print(f"OOF AUROC={auroc:.3f}  AUPRC={auprc:.3f}")

    fpr, tpr, thr = roc_curve(y, oof_pred)
    spec = 1 - fpr
    best_thr, best_spec = 0.5, -1.0
    for t, se, sp in zip(thr, tpr, spec):
        if se >= 0.90 and sp > best_spec:
            best_thr, best_spec = float(t), float(sp)
    low_thr  = float(np.clip(best_thr * 0.7, 0.05, 0.5))
    high_thr = float(np.clip(max(best_thr, 0.5), 0.5, 0.95))

    y_hat = (oof_pred >= best_thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, y_hat).ravel()
    sens = tp / (tp + fn + 1e-9); spec_ = tn / (tn + fp + 1e-9)
    print(f"OOF Sens={sens:.3f}  Spec={spec_:.3f}  TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"Chosen threshold={best_thr:.3f}  Buckets: Low<{low_thr:.2f}, High≥{high_thr:.2f}")

    # Refit on all data and save
    pipe.fit(X, y)
    joblib.dump(pipe, OUT_MODEL)
    with open(OUT_THRESH, "w") as f:
        json.dump({"binary": best_thr, "low": low_thr, "high": high_thr}, f, indent=2)
    print(f"Saved model → {OUT_MODEL}")
    print(f"Saved thresholds → {OUT_THRESH}")

if __name__ == "__main__":
    main()
