# test_model.py — harder synthetic, noise + overlap + calibration + ablations
import os, numpy as np, pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import (roc_auc_score, accuracy_score, f1_score, brier_score_loss,
                             classification_report, confusion_matrix)
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV

np.random.seed(42)

def expected_calibration_error(y_true, p, n_bins=10):
    bins = np.linspace(0,1,n_bins+1); ece=0.0; total=len(p)
    for i in range(n_bins):
        lo,hi = bins[i],bins[i+1]
        m = (p>=lo)&(p<(hi if i<n_bins-1 else hi))
        if m.sum()==0: continue
        ece += (m.sum()/total)*abs(p[m].mean()-y_true[m].mean())
    return ece

# ----- 1) DATA: real CSV if present; else harder synthetic -----
if os.path.exists("real_world_swe_labs_biopsy.csv"):
    df = pd.read_csv("real_world_swe_labs_biopsy.csv")
    df["FibrosisNumeric"] = df["FibrosisStage"].astype(str).str.extract(r"F(\d)").astype(int)
else:
    n = 600
    # latent "disease severity" ~ N(0,1)
    s = np.random.normal(0, 1, n)

    # generate features from s + noise (units approximate)
    SWE_kPa = np.clip(8 + 3.2*s + np.random.normal(0, 2.2, n), 2.5, 35)      # wide overlap
    ALT = np.clip(35 + 10*s + np.random.normal(0, 15, n), 10, 200)
    AST = np.clip(38 + 12*s + np.random.normal(0, 18, n), 10, 250)
    Platelets = np.clip(240 - 55*s + np.random.normal(0, 40, n), 40, 600)
    Albumin = np.clip(4.4 - 0.35*s + np.random.normal(0, 0.3, n), 2.0, 5.5)
    Bilirubin = np.clip(np.exp(np.log(0.9 + 0.35*np.maximum(s, -1)) +
                        np.random.normal(0, 0.35, n)), 0.2, 6.0)
    Age = np.clip(50 + 8*s + np.random.normal(0, 8, n), 18, 90).astype(int)
    Sex = (np.random.rand(n) < 0.52).astype(int)
    BMI = np.clip(27 + 2.0*s + np.random.normal(0, 3.0, n), 16, 45)
    HBV = (np.random.rand(n) < (0.05 + 0.05*np.maximum(s,0))).astype(int)
    HCV = (np.random.rand(n) < (0.06 + 0.07*np.maximum(s,0))).astype(int)

    # stage from severity (thresholds), then add biopsy noise (10%)
    cuts = np.percentile(s, [20, 45, 70, 85])  # not perfectly aligned: more overlap
    st = np.digitize(s, cuts)                  # 0..4  -> F0..F4
    FibrosisNumeric = st.copy()
    # flip 10% of labels to simulate biopsy misclassification
    flip = np.random.rand(n) < 0.10
    FibrosisNumeric[flip] = np.random.randint(0,5, flip.sum())

    df = pd.DataFrame({
        "SWE_kPa": np.round(SWE_kPa,2),
        "ALT": ALT.astype(int),
        "AST": AST.astype(int),
        "Platelets": Platelets.astype(int),
        "Albumin_g_dL": np.round(Albumin,2),
        "Bilirubin_mg_dL": np.round(Bilirubin,2),
        "Age": Age, "Sex": Sex, "BMI": np.round(BMI,1),
        "HBV": HBV, "HCV": HCV,
        "FibrosisNumeric": FibrosisNumeric
    })

# binary target: advanced fibrosis F3/F4
y = (df["FibrosisNumeric"] >= 3).astype(int)
features = ["SWE_kPa","ALT","AST","Platelets","Albumin_g_dL",
            "Bilirubin_mg_dL","Age","Sex","BMI","HBV","HCV"]
X = df[features].copy()

# ----- 2) models -----
rf = CalibratedClassifierCV(
    RandomForestClassifier(
        n_estimators=600, max_depth=6, min_samples_leaf=10, min_samples_split=20,
        class_weight="balanced_subsample", random_state=42
    ),
    method="sigmoid", cv=5
)
logit = CalibratedClassifierCV(
    make_pipeline(StandardScaler(), LogisticRegression(max_iter=4000, class_weight="balanced")),
    method="sigmoid", cv=5
)

def evaluate(name, model, X, y):
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    model.fit(Xtr, ytr)
    p = model.predict_proba(Xte)[:,1]
    yhat = (p>=0.5).astype(int)

    print(f"\n=== {name} (holdout) ===")
    print("ROC-AUC:", round(roc_auc_score(yte, p), 3))
    print("Accuracy:", round(accuracy_score(yte, yhat), 3))
    print("F1:", round(f1_score(yte, yhat), 3))
    print("Brier:", round(brier_score_loss(yte, p), 3))
    print("ECE:", round(expected_calibration_error(yte.values, p), 3))
    print("Confusion matrix:\n", confusion_matrix(yte, yhat))
    print(classification_report(yte, yhat, digits=3))

    plt.figure(); plt.hist(p, bins=20); plt.title(f"{name} — Probabilities"); plt.xlabel("P(F3/F4)"); plt.ylabel("Count"); plt.show()

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    aucs = cross_val_score(model, X, y, scoring="roc_auc", cv=cv)
    print(f"{name} 5-fold ROC-AUC: mean={aucs.mean():.3f}  sd={aucs.std():.3f}")

# with SWE
evaluate("RandomForest (calibrated)", rf, X, y)
evaluate("Logistic+Scaling (calibrated)", logit, X, y)

# ablation: without SWE to verify it isn't trivial
X_wo_swe = X.drop(columns=["SWE_kPa"])
evaluate("RandomForest (no SWE)", rf, X_wo_swe, y)
evaluate("Logistic+Scaling (no SWE)", logit, X_wo_swe, y)
