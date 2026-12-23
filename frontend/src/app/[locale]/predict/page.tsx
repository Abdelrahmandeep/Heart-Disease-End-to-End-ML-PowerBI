"use client";

import { useTranslations } from "next-intl";
import { motion, AnimatePresence } from "framer-motion";
import { useState } from "react";
import { predictAPI } from "@/lib/api";
import { getRiskColor, getRiskBgColor, getSegmentTextColor } from "@/lib/utils";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, ReferenceLine,
} from "recharts";

// ── Form Options ───────────────────────────────────────────
const AGE_OPTIONS = [
  "18-24", "25-29", "30-34", "35-39", "40-44", "45-49",
  "50-54", "55-59", "60-64", "65-69", "70-74", "75-79", "80 or older",
];
const RACE_OPTIONS = [
  "White", "Black", "Asian", "American Indian/Alaskan Native",
  "Hispanic", "Other",
];
const HEALTH_OPTIONS = ["Excellent", "Very good", "Good", "Fair", "Poor"];
const DIABETIC_OPTIONS = ["No", "Yes", "Yes (during pregnancy)", "No, borderline diabetes"];

interface PredictionResult {
  probability: number;
  prediction: number;
  diagnosis: string;
  risk_score: number;
  risk_tier: string;
  patient_segment: number;
  patient_segment_label: string;
  shap_values: { feature: string; value: number; contribution: number }[];
  base_value: number;
}

export default function PredictPage() {
  const t = useTranslations("predict");
  const tR = useTranslations("results");
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    age_category: "45-49",
    sex: "Male",
    race: "White",
    bmi: 28.0,
    gen_health: "Good",
    physical_health: 5,
    mental_health: 3,
    sleep_time: 7,
    diff_walking: "No",
    stroke: "No",
    diabetic: "No",
    asthma: "No",
    kidney_disease: "No",
    skin_cancer: "No",
    smoking: "No",
    alcohol_drinking: "No",
    physical_activity: "Yes",
  });

  const updateForm = (key: string, value: string | number) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSubmit = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await predictAPI.predict(form);
      setResult(res.data);
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setError(
        error.response?.data?.detail ||
        "Prediction failed. Make sure you are logged in and the API is running."
      );
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setResult(null);
    setStep(1);
  };

  // ── Toggle Component ─────────────────────────────────────
  const Toggle = ({
    label,
    field,
    value,
  }: {
    label: string;
    field: string;
    value: string;
  }) => (
    <div className="flex items-center justify-between py-2">
      <span className="text-sm text-text-secondary">{label}</span>
      <button
        type="button"
        onClick={() => updateForm(field, value === "Yes" ? "No" : "Yes")}
        className={`relative w-12 h-6 rounded-full transition-colors ${
          value === "Yes" ? "bg-primary" : "bg-white/10"
        }`}
      >
        <span
          className={`absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white transition-transform ${
            value === "Yes" ? "translate-x-6" : ""
          }`}
        />
      </button>
    </div>
  );

  // ═══════════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════════

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center mb-10"
      >
        <h1 className="text-3xl font-bold gradient-text">{t("title")}</h1>
        <p className="text-text-muted mt-2">{t("subtitle")}</p>
      </motion.div>

      <AnimatePresence mode="wait">
        {!result ? (
          /* ── FORM ─────────────────────────────────────────── */
          <motion.div
            key="form"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            {/* Progress Bar */}
            <div className="flex gap-2 mb-8">
              {[1, 2, 3].map((s) => (
                <div
                  key={s}
                  className={`flex-1 h-1.5 rounded-full transition-colors ${
                    s <= step ? "bg-primary" : "bg-white/10"
                  }`}
                />
              ))}
            </div>

            {/* Step Labels */}
            <div className="flex justify-between mb-6">
              {[t("step1"), t("step2"), t("step3")].map((label, i) => (
                <span
                  key={i}
                  className={`text-xs font-medium ${
                    i + 1 <= step ? "text-primary" : "text-text-muted"
                  }`}
                >
                  {label}
                </span>
              ))}
            </div>

            <div className="glass-card p-8">
              {/* Step 1: Demographics */}
              {step === 1 && (
                <motion.div
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="space-y-5"
                >
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("age")}</label>
                    <select value={form.age_category} onChange={(e) => updateForm("age_category", e.target.value)}
                      className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary outline-none text-text-primary transition">
                      {AGE_OPTIONS.map((opt) => <option key={opt} value={opt} className="bg-bg-primary">{opt}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("sex")}</label>
                    <div className="flex gap-3">
                      {["Male", "Female"].map((s) => (
                        <button key={s} type="button" onClick={() => updateForm("sex", s)}
                          className={`flex-1 py-3 rounded-xl text-sm font-medium border transition ${
                            form.sex === s ? "bg-primary/10 border-primary text-primary" : "border-border text-text-muted hover:border-border-hover"
                          }`}>
                          {s === "Male" ? t("male") : t("female")}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("race")}</label>
                    <select value={form.race} onChange={(e) => updateForm("race", e.target.value)}
                      className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary outline-none text-text-primary transition">
                      {RACE_OPTIONS.map((opt) => <option key={opt} value={opt} className="bg-bg-primary">{opt}</option>)}
                    </select>
                  </div>
                </motion.div>
              )}

              {/* Step 2: Health Metrics */}
              {step === 2 && (
                <motion.div
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="space-y-5"
                >
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("bmi")} — {form.bmi}</label>
                    <input type="range" min="10" max="60" step="0.1" value={form.bmi}
                      onChange={(e) => updateForm("bmi", parseFloat(e.target.value))}
                      className="w-full accent-primary" />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("genHealth")}</label>
                    <select value={form.gen_health} onChange={(e) => updateForm("gen_health", e.target.value)}
                      className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary outline-none text-text-primary transition">
                      {HEALTH_OPTIONS.map((opt) => <option key={opt} value={opt} className="bg-bg-primary">{opt}</option>)}
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("physicalHealth")}</label>
                      <input type="number" min="0" max="30" value={form.physical_health}
                        onChange={(e) => updateForm("physical_health", parseInt(e.target.value))}
                        className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary outline-none text-text-primary transition" />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("mentalHealth")}</label>
                      <input type="number" min="0" max="30" value={form.mental_health}
                        onChange={(e) => updateForm("mental_health", parseInt(e.target.value))}
                        className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary outline-none text-text-primary transition" />
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("sleepTime")} — {form.sleep_time}h</label>
                    <input type="range" min="1" max="16" step="0.5" value={form.sleep_time}
                      onChange={(e) => updateForm("sleep_time", parseFloat(e.target.value))}
                      className="w-full accent-primary" />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-text-secondary mb-1.5">{t("diabetic")}</label>
                    <select value={form.diabetic} onChange={(e) => updateForm("diabetic", e.target.value)}
                      className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary outline-none text-text-primary transition">
                      {DIABETIC_OPTIONS.map((opt) => <option key={opt} value={opt} className="bg-bg-primary">{opt}</option>)}
                    </select>
                  </div>
                  <Toggle label={t("stroke")} field="stroke" value={form.stroke} />
                  <Toggle label={t("diffWalking")} field="diff_walking" value={form.diff_walking} />
                  <Toggle label={t("asthma")} field="asthma" value={form.asthma} />
                  <Toggle label={t("kidneyDisease")} field="kidney_disease" value={form.kidney_disease} />
                  <Toggle label={t("skinCancer")} field="skin_cancer" value={form.skin_cancer} />
                </motion.div>
              )}

              {/* Step 3: Lifestyle */}
              {step === 3 && (
                <motion.div
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="space-y-5"
                >
                  <Toggle label={t("smoking")} field="smoking" value={form.smoking} />
                  <Toggle label={t("alcohol")} field="alcohol_drinking" value={form.alcohol_drinking} />
                  <Toggle label={t("physicalActivity")} field="physical_activity" value={form.physical_activity} />
                </motion.div>
              )}

              {/* Error */}
              {error && (
                <div className="mt-4 p-3 rounded-lg bg-danger/10 border border-danger/30 text-danger text-sm">
                  {error}
                </div>
              )}

              {/* Navigation */}
              <div className="flex gap-3 mt-8">
                {step > 1 && (
                  <button
                    onClick={() => setStep(step - 1)}
                    className="px-6 py-3 rounded-xl border border-border text-text-secondary hover:bg-white/5 transition"
                  >
                    {t("prev")}
                  </button>
                )}
                {step < 3 ? (
                  <button
                    onClick={() => setStep(step + 1)}
                    className="flex-1 py-3 rounded-xl font-semibold bg-primary hover:bg-primary-dark text-white transition shadow-lg shadow-primary/20"
                  >
                    {t("next")} →
                  </button>
                ) : (
                  <button
                    onClick={handleSubmit}
                    disabled={loading}
                    className="flex-1 py-3 rounded-xl font-semibold bg-primary hover:bg-primary-dark text-white transition shadow-lg shadow-primary/20 disabled:opacity-50"
                  >
                    {loading ? "🧠 Analyzing..." : t("submit")}
                  </button>
                )}
              </div>
            </div>
          </motion.div>
        ) : (
          /* ── RESULTS ──────────────────────────────────────── */
          <motion.div
            key="results"
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="space-y-6"
          >
            {/* Diagnosis Card */}
            <div
              className={`glass-card p-8 text-center border ${
                result.prediction === 1
                  ? "border-danger/50 glow-red"
                  : "border-success/50 glow-green"
              }`}
            >
              <span className="text-5xl block mb-4">
                {result.prediction === 1 ? "⚠️" : "✅"}
              </span>
              <p className="text-4xl font-bold mb-2">
                {(result.probability * 100).toFixed(1)}%
              </p>
              <p
                className={`text-lg font-semibold ${
                  result.prediction === 1 ? "text-danger" : "text-success"
                }`}
              >
                {result.prediction === 1 ? tR("positive") : tR("negative")}
              </p>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="glass-card p-4 text-center">
                <p className="text-xs text-text-muted">{tR("riskScore")}</p>
                <p className="text-2xl font-bold gradient-text">{result.risk_score}/10</p>
              </div>
              <div className={`glass-card p-4 text-center border ${getRiskBgColor(result.risk_tier)}`}>
                <p className="text-xs text-text-muted">{tR("riskTier")}</p>
                <p className={`text-2xl font-bold ${getRiskColor(result.risk_tier)}`}>
                  {result.risk_tier}
                </p>
              </div>
              <div className="glass-card p-4 text-center">
                <p className="text-xs text-text-muted">{tR("segment")}</p>
                <p className={`text-lg font-bold ${getSegmentTextColor(result.patient_segment_label)}`}>
                  {result.patient_segment_label}
                </p>
              </div>
              <div className="glass-card p-4 text-center">
                <p className="text-xs text-text-muted">Threshold</p>
                <p className="text-lg font-bold text-text-primary">
                  {(result.threshold_used * 100).toFixed(2)}%
                </p>
              </div>
            </div>

            {/* SHAP Chart */}
            {result.shap_values && result.shap_values.length > 0 && (
              <div className="glass-card p-6">
                <h3 className="text-lg font-bold text-text-primary mb-1">
                  {tR("shapTitle")}
                </h3>
                <p className="text-xs text-text-muted mb-4">
                  {tR("shapDescription")}
                </p>
                <ResponsiveContainer width="100%" height={400}>
                  <BarChart
                    data={result.shap_values.slice(0, 12)}
                    layout="vertical"
                    margin={{ top: 5, right: 30, left: 100, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                    <XAxis type="number" stroke="#718096" fontSize={11} />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      stroke="#718096"
                      fontSize={11}
                      width={90}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#16213E",
                        border: "1px solid rgba(255,255,255,0.1)",
                        borderRadius: "8px",
                        color: "#F0F0F0",
                      }}
                    />
                    <ReferenceLine x={0} stroke="#718096" />
                    <Bar dataKey="contribution" radius={[0, 4, 4, 0]}>
                      {result.shap_values.slice(0, 12).map((entry, index) => (
                        <Cell
                          key={index}
                          fill={entry.contribution > 0 ? "#E74C3C" : "#27AE60"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Actions */}
            <div className="flex gap-3">
              <button
                onClick={resetForm}
                className="flex-1 py-3 rounded-xl font-semibold bg-primary hover:bg-primary-dark text-white transition shadow-lg shadow-primary/20"
              >
                {tR("newPrediction")}
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
