#!/usr/bin/env python
# autotest_api.py
# Auto-test the Liver Elastography API using a CSV of cases.
# Usage:
#   py autotest_api.py --csv balanced_confusion_cases.csv --api http://127.0.0.1:8000 --threshold 0.5 --workers 8

import argparse
import os
import sys
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import requests

# Optional: metrics
try:
    from sklearn.metrics import confusion_matrix, classification_report, roc_auc_score, average_precision_score
    SKLEARN_OK = True
except Exception:
    SKLEARN_OK = False

def post_predict(api_base: str, row: dict, timeout: float = 8.0) -> dict:
    url = api_base.rstrip('/') + "/predict"
    payload = {
        "SWE_kPa": float(row.get("SWE_kPa", 0)),
        "ALT": float(row.get("ALT", 0)),
        "AST": float(row.get("AST", 0)),
        "Platelets": float(row.get("Platelets", 0)),
        "Albumin": float(row.get("Albumin", 0)),
        "Bilirubin": float(row.get("Bilirubin", 0)),
        "Age": int(row.get("Age", 0)),
        "Sex": int(row.get("Sex", 0)),
        "BMI": float(row.get("BMI", 0)),
        "AlcoholDrinksPerWeek": float(row.get("AlcoholDrinksPerWeek", 0)),
        "Diabetes": int(row.get("Diabetes", 0)),
        "MetabolicSyndrome": int(row.get("MetabolicSyndrome", 0)),
        "Hypertension": int(row.get("Hypertension", 0)),
        "Dyslipidemia": int(row.get("Dyslipidemia", 0)),
        "Obesity": int(row.get("Obesity", 0)),
        "HBV": int(row.get("HBV", 0)),
        "HCV": int(row.get("HCV", 0)),
        "NAFLD": int(row.get("NAFLD", 0)),
        "AlcoholUseDisorder": int(row.get("AlcoholUseDisorder", 0)),
    }
    r = requests.post(url, json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()

def main():
    p = argparse.ArgumentParser(description="Auto-test Liver Elastography API with CSV cases.")
    p.add_argument("--csv", required=True, help="Path to CSV (e.g., balanced_confusion_cases.csv)")
    p.add_argument("--api", default=os.environ.get("API_BASE", "http://127.0.0.1:8000"),
                   help="API base URL (default: http://127.0.0.1:8000 or $API_BASE)")
    p.add_argument("--threshold", type=float, default=0.5, help="Decision threshold for positive class (default: 0.5)")
    p.add_argument("--workers", type=int, default=8, help="Parallel requests (default: 8)")
    p.add_argument("--timeout", type=float, default=8.0, help="Request timeout seconds (default: 8.0)")
    p.add_argument("--print_failures", action="store_true", help="Print rows that failed/errored")
    args = p.parse_args()

    df = pd.read_csv(args.csv)
    required = ["SWE_kPa","ALT","AST","Platelets","Albumin","Bilirubin","Age","Sex","BMI",
                "AlcoholDrinksPerWeek","Diabetes","MetabolicSyndrome","Hypertension","Dyslipidemia",
                "Obesity","HBV","HCV","NAFLD","AlcoholUseDisorder"]
    for col in required:
        if col not in df.columns:
            print(f"[ERROR] Missing required column: {col}", file=sys.stderr)
            sys.exit(2)

    # Optional columns
    scenario_col = "Scenario" if "Scenario" in df.columns else None
    intended_col = "intended_outcome" if "intended_outcome" in df.columns else None
    target_col = "fibrosis_target" if "fibrosis_target" in df.columns else None

    rows = df.to_dict(orient="records")
    preds = []
    probs = []
    y_true = []

    # Parallel requests
    futures = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        for i, row in enumerate(rows):
            futures.append(ex.submit(post_predict, args.api, row, args.timeout))

        for i, fut in enumerate(as_completed(futures)):
            try:
                res = fut.result()
                p = float(res.get("risk_probability", 0.0))
                probs.append(p)
                preds.append(1 if p >= args.threshold else 0)
            except Exception as e:
                if args.print_failures:
                    print(f"[FAIL] Row {i}: {getattr(e, 'response', e)}", file=sys.stderr)
                probs.append(float("nan"))
                preds.append(None)

    # Align vectors
    if target_col:
        y_true = [int(r.get(target_col, 0)) for r in rows]
    else:
        y_true = [None] * len(rows)

    # Build results DataFrame
    out = pd.DataFrame({
        "pred_prob": probs,
        "pred_label": preds,
    })
    if target_col:
        out[target_col] = y_true
    if scenario_col:
        out[scenario_col] = [r.get(scenario_col, "") for r in rows]
    if intended_col:
        out[intended_col] = [r.get(intended_col, "") for r in rows]

    # Metrics
    print("\n=== SUMMARY ===")
    n_req = len(rows)
    n_ok = sum(1 for p in preds if p is not None)
    n_err = n_req - n_ok
    print(f"Requests: {n_req} | OK: {n_ok} | Errors: {n_err}")
    print(f"Threshold: {args.threshold:.2f}")
    if target_col and SKLEARN_OK and n_ok == n_req:
        try:
            import numpy as np
            y_pred = np.array(preds, dtype=int)
            y_true_arr = np.array(y_true, dtype=int)
            cm = confusion_matrix(y_true_arr, y_pred, labels=[0,1])
            print("\nConfusion matrix (rows=true, cols=pred):")
            print(cm)
            print("\nClassification report:")
            print(classification_report(y_true_arr, y_pred, digits=3))

            # AUCs
            auc_roc = roc_auc_score(y_true_arr, probs)
            auc_pr = average_precision_score(y_true_arr, probs)
            print(f"ROC AUC: {auc_roc:.3f} | PR AUC: {auc_pr:.3f}")
        except Exception as e:
            print(f"[WARN] Metrics skipped: {e}")

    # Per-scenario breakdown
    if scenario_col:
        print("\nPer-scenario summary (count, mean prob, % predicted positive):")
        grp = out.groupby(scenario_col, dropna=False).agg(
            n=("pred_prob", "count"),
            mean_prob=("pred_prob", "mean"),
            pct_pred_pos=("pred_label", lambda s: (pd.Series(s).fillna(-1).eq(1).mean())*100.0)
        ).sort_values("pct_pred_pos", ascending=False)
        with pd.option_context('display.max_rows', None, 'display.max_colwidth', 120):
            print(grp.round(3))

    # Save detailed results
    out_path = os.path.splitext(args.csv)[0] + "_predictions.csv"
    out.to_csv(out_path, index=False)
    print(f"\nSaved detailed predictions to: {out_path}")

if __name__ == "__main__":
    main()
