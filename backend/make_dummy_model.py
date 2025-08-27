# Quick-and-dirty toy model so /predict uses predict_proba()
import numpy as np
from sklearn.linear_model import LogisticRegression
import joblib

FEATURE_ORDER = [
    "SWE_kPa", "ALT", "AST", "Platelets", "Albumin", "Bilirubin",
    "Age", "Sex", "BMI", "AlcoholDrinksPerWeek",
    "Diabetes", "MetabolicSyndrome", "Hypertension", "Dyslipidemia",
    "Obesity", "HBV", "HCV", "NAFLD", "AlcoholUseDisorder"
]

rng = np.random.default_rng(42)
N = 1200
X = rng.normal(0, 1, size=(N, len(FEATURE_ORDER)))

# Make SWE_kPa a strong predictor
X[:, 0] = rng.uniform(3, 40, size=N)                    # SWE
X[:, 2] += (X[:, 0] - 12) * 0.08                        # AST ~ SWE
X[:, 1] += (X[:, 0] - 12) * 0.07                        # ALT ~ SWE
X[:, 3] = np.clip(200 - (X[:, 0] * 2.0) + rng.normal(0, 10, N), 50, 400)  # Platelets

# Prob ~ sigmoid(0.2*SWE + 0.01*AST + 0.01*ALT - 0.006*Platelets)
logit = 0.2*X[:,0] + 0.01*X[:,2] + 0.01*X[:,1] - 0.006*X[:,3] - 1.0
p = 1/(1+np.exp(-logit))
y = (p > 0.5).astype(int)

clf = LogisticRegression(max_iter=1000)
clf.fit(X, y)
joblib.dump(clf, "liver_fibrosis_model.pkl")
print("Saved model to liver_fibrosis_model.pkl")
