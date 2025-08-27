import React, { useEffect, useState } from "react";

/** API defaults (override via .env if needed) */
const API_BASE = import.meta.env.VITE_API_BASE ?? "";
const PREDICT_PATH = import.meta.env.VITE_API_PREDICT_PATH ?? "/predict";

/* ---------- Styles ---------- */
const page = { minHeight: "100vh", background: "#f8fafc", padding: 24 };
const container = { maxWidth: 980, margin: "0 auto" };
const card = { background: "#fff", border: "1px solid #e5e7eb", borderRadius: 16, padding: 16, marginBottom: 16, boxShadow: "0 1px 2px rgba(0,0,0,0.04)" };
const h1 = { fontSize: 24, fontWeight: 800, color: "#111827", marginBottom: 4 };
const sub = { color: "#6b7280", marginBottom: 12 };
const sectionTitle = { fontWeight: 700, color: "#111827", margin: "6px 0 8px" };
const row = { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 };
const col = { display: "flex", flexDirection: "column", gap: 6 };
const label = { fontWeight: 600, color: "#111827" };
const hint = { fontSize: 12, color: "#6b7280" };
const input = { border: "1px solid #d1d5db", borderRadius: 10, padding: "10px 12px", background: "#fff", color: "#111827", outline: "none" };
const select = { ...input, paddingRight: 28 };
const btnBar = { display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 };
const btnPrimary = { background: "#111827", color: "#fff", padding: "10px 16px", borderRadius: 10, border: "1px solid #111827", cursor: "pointer" };
const btnGhost = { background: "#fff", color: "#111827", padding: "10px 16px", borderRadius: 10, border: "1px solid #d1d5db", cursor: "pointer" };
const btnGhostSmall = { background: "#fff", color: "#111827", padding: "6px 10px", borderRadius: 8, border: "1px solid #d1d5db", cursor: "pointer" };
const errorBox = { background: "#FEF2F2", border: "1px solid #FCA5A5", color: "#991B1B", padding: "10px 12px", borderRadius: 8, marginBottom: 8 };
const okBox = { background: "#F0FDF4", border: "1px solid #86EFAC", color: "#166534", padding: "10px 12px", borderRadius: 8, marginTop: 8 };

/* ---------- Helpers ---------- */
const numOrNull = (v) => {
  const s = (v ?? "").toString().trim();
  if (s === "") return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
};

const persistKey = "liverswe.form.v2";

export default function App() {
  // Required
  const [swe, setSWE] = useState("");
  const [ast, setAST] = useState("");
  const [alt, setALT] = useState("");
  const [platelets, setPlatelets] = useState("");
  const [albumin, setAlbumin] = useState("");
  const [bilirubin, setBilirubin] = useState("");

  // Optional context
  const [age, setAge] = useState("");
  const [sex, setSex] = useState("");
  const [bmi, setBMI] = useState("");

  // Risk factors
  const [diabetes, setDiabetes] = useState(false);
  const [htn, setHTN] = useState(false);
  const [dyslip, setDyslip] = useState(false);
  const [alcohol, setAlcohol] = useState(false);
  const [hbv, setHBV] = useState(false);
  const [hcv, setHCV] = useState(false);

  // Optional biopsy
  const [biopsyStage, setBiopsyStage] = useState("");

  // UI
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  // Restore last values
  useEffect(() => {
    const raw = localStorage.getItem(persistKey);
    if (!raw) return;
    try {
      const s = JSON.parse(raw);
      setSWE(s.swe ?? "");
      setAST(s.ast ?? "");
      setALT(s.alt ?? "");
      setPlatelets(s.platelets ?? "");
      setAlbumin(s.albumin ?? "");
      setBilirubin(s.bilirubin ?? "");
      setAge(s.age ?? "");
      setSex(s.sex ?? "");
      setBMI(s.bmi ?? "");
      setDiabetes(!!s.diabetes);
      setHTN(!!s.htn);
      setDyslip(!!s.dyslip);
      setAlcohol(!!s.alcohol);
      setHBV(!!s.hbv);
      setHCV(!!s.hcv);
      setBiopsyStage(s.biopsyStage ?? "");
    } catch {}
  }, []);

  // Persist on change
  useEffect(() => {
    const s = {
      swe, ast, alt, platelets, albumin, bilirubin,
      age, sex, bmi, diabetes, htn, dyslip, alcohol, hbv, hcv, biopsyStage
    };
    localStorage.setItem(persistKey, JSON.stringify(s));
  }, [swe, ast, alt, platelets, albumin, bilirubin, age, sex, bmi, diabetes, htn, dyslip, alcohol, hbv, hcv, biopsyStage]);

  const validate = () => {
    if (
      numOrNull(swe) === null ||
      numOrNull(ast) === null ||
      numOrNull(alt) === null ||
      numOrNull(platelets) === null ||
      numOrNull(albumin) === null ||
      numOrNull(bilirubin) === null
    ) return "Please fill all required numeric fields (SWE, AST, ALT, Platelets, Albumin, Bilirubin).";
    return "";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);

    const v = validate();
    if (v) { setError(v); return; }

    const payload = {
      SWE_kPa: numOrNull(swe),
      AST: numOrNull(ast),
      ALT: numOrNull(alt),
      Platelets: numOrNull(platelets),
      Albumin: numOrNull(albumin),
      Bilirubin: numOrNull(bilirubin),
      Age: numOrNull(age),
      Sex: sex || null,
      BMI: numOrNull(bmi),
      Diabetes: !!diabetes,
      Hypertension: !!htn,
      Dyslipidemia: !!dyslip,
      AlcoholHeavyUse: !!alcohol,
      HBV: !!hbv,
      HCV: !!hcv,
      biopsy_stage: biopsyStage || null,
    };

    try {
      setBusy(true);
      const res = await fetch(`${API_BASE}${PREDICT_PATH}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": import.meta.env.VITE_API_KEY ?? ""
        },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
      const data = await res.json();
      setResult(data);
    } catch (err) {
      setError(err.message || String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleReset = () => {
    setSWE(""); setAST(""); setALT(""); setPlatelets(""); setAlbumin(""); setBilirubin("");
    setAge(""); setSex(""); setBMI("");
    setDiabetes(false); setHTN(false); setDyslip(false); setAlcohol(false);
    setHBV(false); setHCV(false);
    setBiopsyStage("");
    setError(""); setResult(null);
    localStorage.removeItem(persistKey);
  };

  const fillExample = () => {
    setSWE("12.8"); setAST("65"); setALT("72"); setPlatelets("210");
    setAlbumin("4.1"); setBilirubin("1.0");
    setAge("45"); setSex("female"); setBMI("27.5");
    setDiabetes(false); setHTN(false); setDyslip(true); setAlcohol(false);
    setHBV(false); setHCV(false);
    setBiopsyStage("");
  };

  return (
    <div style={page}>
      <div style={container}>
        <div style={{ ...card, marginBottom: 20 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
            <div>
              <h1 style={h1}>Liver Fibrosis Risk (SWE + Labs)</h1>
              <div style={sub}>Backend: <code>{API_BASE || "(same origin)"}{PREDICT_PATH}</code></div>
            </div>
            <button style={btnGhostSmall} onClick={fillExample} type="button">Fill example</button>
          </div>

          {error && <div style={errorBox}>{error}</div>}

          <form onSubmit={handleSubmit}>
            <div style={sectionTitle}>Elastography</div>
            <div style={row}>
              <div style={col}>
                <label style={label}>SWE (kPa) *</label>
                <input style={input} inputMode="decimal" value={swe} onChange={(e)=>setSWE(e.target.value)} placeholder="e.g. 12.5" />
                <small style={hint}>Shear-wave elastography / VCTE</small>
              </div>
            </div>

            <div style={sectionTitle}>Laboratories</div>
            <div style={row}>
              <div style={col}>
                <label style={label}>AST (U/L) *</label>
                <input style={input} inputMode="numeric" value={ast} onChange={(e)=>setAST(e.target.value)} placeholder="e.g. 40" />
              </div>
              <div style={col}>
                <label style={label}>ALT (U/L) *</label>
                <input style={input} inputMode="numeric" value={alt} onChange={(e)=>setALT(e.target.value)} placeholder="e.g. 45" />
              </div>
            </div>
            <div style={row}>
              <div style={col}>
                <label style={label}>Platelets (×10³/µL) *</label>
                <input style={input} inputMode="numeric" value={platelets} onChange={(e)=>setPlatelets(e.target.value)} placeholder="e.g. 200" />
              </div>
              <div style={col}>
                <label style={label}>Albumin (g/dL) *</label>
                <input style={input} inputMode="decimal" value={albumin} onChange={(e)=>setAlbumin(e.target.value)} placeholder="e.g. 4.0" />
              </div>
            </div>
            <div style={row}>
              <div style={col}>
                <label style={label}>Bilirubin (mg/dL) *</label>
                <input style={input} inputMode="decimal" value={bilirubin} onChange={(e)=>setBilirubin(e.target.value)} placeholder="e.g. 1.0" />
              </div>
            </div>

            <div style={sectionTitle}>Demographics</div>
            <div style={row}>
              <div style={col}>
                <label style={label}>Age (years)</label>
                <input style={input} inputMode="numeric" value={age} onChange={(e)=>setAge(e.target.value)} placeholder="e.g. 50" />
              </div>
              <div style={col}>
                <label style={label}>Sex</label>
                <select style={select} value={sex} onChange={(e)=>setSex(e.target.value)}>
                  <option value="">—</option>
                  <option value="female">female</option>
                  <option value="male">male</option>
                </select>
              </div>
            </div>
            <div style={row}>
              <div style={col}>
                <label style={label}>BMI (kg/m²)</label>
                <input style={input} inputMode="decimal" value={bmi} onChange={(e)=>setBMI(e.target.value)} placeholder="e.g. 27.5" />
              </div>
            </div>

            <div style={sectionTitle}>Risk factors / Comorbidities</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 12 }}>
              <label style={{ ...label, display: "flex", alignItems: "center", gap: 8 }}>
                <input type="checkbox" checked={diabetes} onChange={(e)=>setDiabetes(e.target.checked)} /> Diabetes
              </label>
              <label style={{ ...label, display: "flex", alignItems: "center", gap: 8 }}>
                <input type="checkbox" checked={htn} onChange={(e)=>setHTN(e.target.checked)} /> Hypertension
              </label>
              <label style={{ ...label, display: "flex", alignItems: "center", gap: 8 }}>
                <input type="checkbox" checked={dyslip} onChange={(e)=>setDyslip(e.target.checked)} /> Dyslipidemia
              </label>
              <label style={{ ...label, display: "flex", alignItems: "center", gap: 8 }}>
                <input type="checkbox" checked={alcohol} onChange={(e)=>setAlcohol(e.target.checked)} /> Heavy alcohol use
              </label>
              <label style={{ ...label, display: "flex", alignItems: "center", gap: 8 }}>
                <input type="checkbox" checked={hbv} onChange={(e)=>setHBV(e.target.checked)} /> HBV
              </label>
              <label style={{ ...label, display: "flex", alignItems: "center", gap: 8 }}>
                <input type="checkbox" checked={hcv} onChange={(e)=>setHCV(e.target.checked)} /> HCV
              </label>
            </div>

            <div style={sectionTitle}>Biopsy (optional)</div>
            <div style={row}>
              <div style={col}>
                <label style={label}>Stage</label>
                <select style={select} value={biopsyStage} onChange={(e)=>setBiopsyStage(e.target.value)}>
                  <option value="">No biopsy / unknown</option>
                  <option value="F0">F0</option>
                  <option value="F1">F1</option>
                  <option value="F2">F2</option>
                  <option value="F3">F3</option>
                  <option value="F4">F4</option>
                </select>
                <small style={hint}>If provided, result shows TP/TN/FP/FN.</small>
              </div>
            </div>

            <div style={btnBar}>
              <button style={{ ...btnPrimary, opacity: busy ? 0.7 : 1 }} type="submit" disabled={busy}>
                {busy ? "Analyzing…" : "Predict risk"}
              </button>
              <button style={btnGhost} type="button" onClick={handleReset}>Reset</button>
            </div>
          </form>
        </div>

        {result && (
          <div style={card}>
            <h2 style={{ ...h1, fontSize: 18, marginBottom: 12 }}>Result</h2>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <div style={col}>
                <div><b>Risk probability:</b> {(result.risk_probability * 100).toFixed(1)}%</div>
                <div><b>Risk bucket:</b> {result.risk_bucket}</div>
                <div><b>Model decision:</b> {result.prediction_is_positive ? "Positive" : "Negative"}</div>
                {result.confusion_label && (<div><b>Against biopsy:</b> {result.confusion_label}</div>)}
              </div>
              <div style={col}>
                <div><b>Explanation:</b></div>
                <div style={{ whiteSpace: "pre-wrap" }}>{result.explanation}</div>
              </div>
            </div>

            {Array.isArray(result.flags) && result.flags.length > 0 && (
              <div style={okBox}>
                <b>Flags (read me):</b>
                <ul style={{ marginTop: 8 }}>
                  {result.flags.map((f, i) => (<li key={i}>{f}</li>))}
                </ul>
              </div>
            )}

            {result.thresholds_used && (
              <details style={{ marginTop: 8 }}>
                <summary style={{ cursor: "pointer" }}>Thresholds used</summary>
                <pre style={{ marginTop: 8, padding: 12, background: "#F9FAFB", borderRadius: 8, overflowX: "auto" }}>{JSON.stringify(result.thresholds_used, null, 2)}</pre>
              </details>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
