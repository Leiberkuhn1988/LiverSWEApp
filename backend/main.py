from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import numpy as np
import joblib
import os

app = FastAPI(title="Liver SWE Fibrosis API")

# CORS (relaxed for dev; safe in same-origin deploy)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Optional simple API key (set env var API_KEY to enable)
API_KEY = os.getenv("API_KEY")

def require_key(x_api_key: str = Header(default=None)):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

# -------- Model load --------
MODEL_PATH = os.path.join(os.path.dirname(__file__), "liver_fibrosis_model.pkl")
model = None
if os.path.exists(MODEL_PATH):
    try:
        model = joblib.load(MODEL_PATH)
        print("Loaded model:", MODEL_PATH)
    except Exception as e:
        print("Error loading model:", e)

# -------- Schemas --------
class PatientData(BaseModel):
    SWE_kPa: float = Field(..., description="Shear Wave Elastography / VCTE in kPa")
    AST: float
    ALT: float
    Platelets: float
    Albumin: float
    Bilirubin: float

    # Optional context
    Age: Optional[int] = None
    Sex: Optional[str] = Field(None, description="female|male")
    BMI: Optional[float] = None
    Diabetes: Optional[bool] = None
    Hypertension: Optional[bool] = None
    Dyslipidemia: Optional[bool] = None
    AlcoholHeavyUse: Optional[bool] = None
    HBV: Optional[bool] = None
    HCV: Optional[bool] = None

    # Optional biopsy to compute TP/TN/FP/FN
    biopsy_stage: Optional[str] = Field(None, description="F0|F1|F2|F3|F4")

class PredictResponse(BaseModel):
    risk_probability: float
    risk_bucket: str
    prediction_is_positive: bool
    flags: List[str]
    explanation: str
    confusion_label: Optional[str] = None  # TP|TN|FP|FN
    thresholds_used: Dict[str, Any]

# -------- Helpers --------
ADVANCED_STAGES = {"F3", "F4"}

def risk_bucket_from_prob(p: float) -> str:
    if p >= 0.70: return "High"
    if p >= 0.30: return "Intermediate"
    return "Low"

def rule_flags(x: PatientData) -> List[str]:
    flags = []
    # False-positive prone
    if x.ALT > 500 or x.AST > 400:
        flags.append("Inflammatory flare (very high ALT/AST) → possible FP")
    if x.Bilirubin >= 2.0:
        flags.append("Cholestasis (bilirubin ≥2 mg/dL) → possible FP")
    if (x.AlcoholHeavyUse is True) and (x.AST > x.ALT) and (x.AST >= 100):
        flags.append("Alcoholic hepatitis pattern → possible FP")
    # Viral hepatitis context (info)
    if (x.HBV is True) or (x.HCV is True):
        flags.append("Chronic viral hepatitis noted (HBV/HCV)")
    # False-negative prone
    if x.Platelets < 150 and x.SWE_kPa < 10:
        flags.append("Low platelets + low stiffness → possible FN")
    if (x.BMI is not None) and (x.BMI >= 35) and (x.SWE_kPa < 12):
        flags.append("High BMI may underestimate stiffness → possible FN")
    if (x.ALT < 45 and x.AST < 45 and x.SWE_kPa < 12):
        flags.append("Normal-ish transaminases with modest stiffness → possible FN (burnt-out disease)")
    return flags

def model_probability(x: PatientData) -> float:
    """
    If a trained model is present, it uses those 6 features (SWE, AST, ALT, Platelets, Albumin, Bilirubin).
    All other fields influence only flags and the fallback logic below.
    """
    feats = np.array([[x.SWE_kPa, x.AST, x.ALT, x.Platelets, x.Albumin, x.Bilirubin]])
    if model is not None:
        try:
            if hasattr(model, "predict_proba"):
                return float(model.predict_proba(feats)[0, 1])
            p = float(model.predict(feats)[0])
            return float(np.clip(p, 0, 1))
        except Exception as e:
            print("Model inference error, falling back:", e)
    # Fallback logistic (tunable)
    z = (
        0.18*x.SWE_kPa
        + 0.0015*x.AST
        + 0.0012*x.ALT
        - 0.002*x.Platelets
        - 0.8*(x.Albumin - 3.5)
        + 0.25*(x.Bilirubin - 1.0)
        - 1.5
    )
    if x.HBV: z += 0.25  # small bump in fallback
    if x.HCV: z += 0.35
    return float(1 / (1 + np.exp(-z)))

def decision_positive(prob: float, x: PatientData) -> bool:
    prob_cut = 0.50
    if x.SWE_kPa >= 14.0:
        return True
    if x.SWE_kPa <= 8.0 and prob < 0.35:
        return False
    return prob >= prob_cut

def confusion_label(pred_is_pos: bool, x: PatientData) -> Optional[str]:
    if not x.biopsy_stage:
        return None
    truth_pos = x.biopsy_stage.upper() in ADVANCED_STAGES
    if pred_is_pos and truth_pos: return "TP"
    if (not pred_is_pos) and (not truth_pos): return "TN"
    if pred_is_pos and (not truth_pos): return "FP"
    return "FN"

# -------- Routes --------
@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/predict", response_model=PredictResponse)
def predict(data: PatientData, _=Depends(require_key)):
    prob = model_probability(data)
    bucket = risk_bucket_from_prob(prob)
    flags = rule_flags(data)
    pred_pos = decision_positive(prob, data)
    label = confusion_label(pred_pos, data)

    expl = [f"prob={prob:.3f} → {bucket}", f"SWE={data.SWE_kPa:.1f} kPa", ("POS" if pred_pos else "NEG")]
    if label:
        expl[-1] += f" ({label})"

    return PredictResponse(
        risk_probability=round(prob, 4),
        risk_bucket=bucket,
        prediction_is_positive=pred_pos,
        flags=flags,
        explanation=" | ".join(expl),
        confusion_label=label,
        thresholds_used={
            "prob_cut": 0.50,
            "swe_pos_if_ge_kpa": 14.0,
            "swe_neg_if_le_kpa_and_prob_lt": {"kPa": 8.0, "prob": 0.35},
            "fp_fn_flag_rules": True
        }
    )

# Serve built frontend if present
FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
if os.path.isdir(FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="spa")
