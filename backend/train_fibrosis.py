import argparse
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, roc_auc_score

FEATURE_ORDER = [
    "SWE_kPa","ALT","AST","Platelets","Albumin","Bilirubin",
    "Age","Sex","BMI","AlcoholDrinksPerWeek",
    "Diabetes","MetabolicSyndrome","Hypertension","Dyslipidemia",
    "Obesity","HBV","HCV","NAFLD","AlcoholUseDisorder"
]
TARGET = "AdvancedFibrosis"

def main(csv_path, out_model):
    print(f"Loading dataset from {csv_path}")
    df = pd.read_csv(csv_path)

    X = df[FEATURE_ORDER].astype(float)
    y = df[TARGET].astype(int)

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))
    ])

    model.fit(X_train, y_train)

    y_prob = model.predict_proba(X_val)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)

    print("Validation ROC-AUC:", roc_auc_score(y_val, y_prob))
    print(classification_report(y_val, y_pred))

    joblib.dump(model, out_model)
    print(f"Model saved to {out_model}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train fibrosis model")
    parser.add_argument(
        "--csv",
        default="../data/patients.csv",   # 👈 default path
        help="Path to training CSV file"
    )
    parser.add_argument(
        "--out",
        default="liver_fibrosis_model.pkl",
        help="Output model filename"
    )
    args = parser.parse_args()
    main(args.csv, args.out)
