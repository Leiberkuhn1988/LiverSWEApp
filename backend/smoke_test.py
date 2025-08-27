import requests

API = "http://127.0.0.1:8000/predict"
payload = {
  "SWE_kPa": 12.5, "ALT": 38, "AST": 45, "Platelets": 220,
  "Albumin": 4.0, "Bilirubin": 1.0, "Age": 40, "Sex": 1, "BMI": 27,
  "AlcoholDrinksPerWeek": 0, "Diabetes": 0, "MetabolicSyndrome": 0,
  "Hypertension": 0, "Dyslipidemia": 0, "Obesity": 0,
  "HBV": 0, "HCV": 0, "NAFLD": 0, "AlcoholUseDisorder": 0
}
r = requests.post(API, json=payload, timeout=8)
print("Status:", r.status_code)
print(r.text)
