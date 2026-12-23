"use client";

import { useTranslations } from "next-intl";
import { motion } from "framer-motion";
import { useState, useEffect } from "react";
import { analyticsAPI } from "@/lib/api";
import { formatNumber, getSegmentHexColor } from "@/lib/utils";
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, AreaChart, Area, RadarChart,
  PolarGrid, PolarAngleAxis, Radar, Legend,
} from "recharts";

const COLORS = ["#E74C3C", "#3498DB", "#27AE60", "#F39C12", "#8E44AD", "#1ABC9C"];

// ── KPI Card ───────────────────────────────────────────────
function KPICard({
  title,
  value,
  subtitle,
  icon,
  delay,
}: {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: string;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay }}
      className="glass-card p-6"
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-text-muted">{title}</p>
          <p className="text-2xl font-bold gradient-text mt-1">{value}</p>
          {subtitle && (
            <p className="text-xs text-text-muted mt-1">{subtitle}</p>
          )}
        </div>
        <span className="text-2xl">{icon}</span>
      </div>
    </motion.div>
  );
}

export default function DashboardPage() {
  const t = useTranslations("dashboard");
  const [overview, setOverview] = useState<Record<string, number | string> | null>(null);
  const [segments, setSegments] = useState<Array<Record<string, number | string>>>([]);
  const [riskDist, setRiskDist] = useState<Array<Record<string, number | string>>>([]);
  const [ageData, setAgeData] = useState<Array<Record<string, number | string>>>([]);
  const [trends, setTrends] = useState<Array<Record<string, number | string>>>([]);
  const [features, setFeatures] = useState<Array<Record<string, number | string>>>([]);
  const [modelPerf, setModelPerf] = useState<Record<string, number | string> | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [ovRes, segRes, riskRes, ageRes, trendRes, featRes, perfRes] =
          await Promise.allSettled([
            analyticsAPI.getOverview(),
            analyticsAPI.getSegments(),
            analyticsAPI.getRiskDistribution(),
            analyticsAPI.getAgeAnalysis(),
            analyticsAPI.getTrends(),
            analyticsAPI.getFeatureImportance(),
            analyticsAPI.getModelPerformance(),
          ]);

        if (ovRes.status === "fulfilled") setOverview(ovRes.value.data);
        if (segRes.status === "fulfilled") setSegments(segRes.value.data);
        if (riskRes.status === "fulfilled") setRiskDist(riskRes.value.data);
        if (ageRes.status === "fulfilled") setAgeData(ageRes.value.data);
        if (trendRes.status === "fulfilled") setTrends(trendRes.value.data);
        if (featRes.status === "fulfilled") setFeatures(featRes.value.data);
        if (perfRes.status === "fulfilled") setModelPerf(perfRes.value.data);
      } catch {
        console.error("Failed to load dashboard data");
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  // Fallback demo data when API is not connected
  const demoOverview = overview || {
    total_patients: 319795,
    heart_disease_percentage: 8.56,
    average_risk_score: 2.34,
    average_age: 53.5,
    average_bmi: 28.3,
  };

  const demoSegments = segments.length > 0 ? segments : [];

  const demoRiskDist = riskDist.length > 0 ? riskDist : [
    { risk_tier: "Low", count: 128000, percentage: 40.0 },
    { risk_tier: "Medium", count: 112000, percentage: 35.0 },
    { risk_tier: "High", count: 57000, percentage: 17.8 },
    { risk_tier: "Critical", count: 22795, percentage: 7.2 },
  ];

  const demoAge = ageData.length > 0 ? ageData : [
    { age_group: "Young", hd_percentage: 2.1, total_count: 72000 },
    { age_group: "Middle", hd_percentage: 6.4, total_count: 95000 },
    { age_group: "Senior", hd_percentage: 14.2, total_count: 98000 },
    { age_group: "Elderly", hd_percentage: 22.8, total_count: 54795 },
  ];

  const demoFeatures = features.length > 0 ? features : [];

  const perfMetrics = modelPerf && modelPerf.status === "verified" ? [
    { label: "ROC-AUC", value: Number(modelPerf.roc_auc).toFixed(4), color: "text-accent" },
    { label: "PR-AUC", value: Number(modelPerf.pr_auc).toFixed(4), color: "text-warning" },
    { label: "Recall", value: `${(Number(modelPerf.recall) * 100).toFixed(2)}%`, color: "text-success" },
    { label: "Brier Score", value: Number(modelPerf.brier).toFixed(4), color: "text-critical" },
  ] : [];

  const demoTrends = trends.length > 0 ? trends : [
    { year: 2018, hd_percentage: 8.2 },
    { year: 2019, hd_percentage: 8.4 },
    { year: 2020, hd_percentage: 8.6 },
    { year: 2021, hd_percentage: 8.8 },
    { year: 2022, hd_percentage: 9.0 },
  ];

  const tooltipStyle = {
    contentStyle: {
      background: "#16213E",
      border: "1px solid rgba(255,255,255,0.1)",
      borderRadius: "8px",
      color: "#F0F0F0",
      fontSize: "12px",
    },
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-12">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center mb-10"
      >
        <h1 className="text-3xl font-bold gradient-text">{t("title")}</h1>
        <p className="text-text-muted mt-2">{t("subtitle")}</p>
      </motion.div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
        <KPICard title={t("totalPatients")} value={formatNumber(Number(demoOverview.total_patients))} icon="👥" delay={0} />
        <KPICard title={t("hdPercentage")} value={`${demoOverview.heart_disease_percentage}%`} icon="🫀" delay={0.1} />
        <KPICard title={t("avgRisk")} value={`${demoOverview.average_risk_score}/10`} icon="📊" delay={0.2} />
        <KPICard title={t("avgAge")} value={`${demoOverview.average_age}`} icon="📅" delay={0.3} />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Risk Distribution Pie */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card p-6">
          <h3 className="text-lg font-semibold text-text-primary mb-4">{t("riskDist")}</h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={demoRiskDist} dataKey="percentage" nameKey="risk_tier" cx="50%" cy="50%" outerRadius={100} innerRadius={50} label={({ name, value }) => `${name}: ${value}%`}>
                {demoRiskDist.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
              </Pie>
              <Tooltip {...tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Patient Segments Bar */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card p-6">
          <h3 className="text-lg font-semibold text-text-primary mb-4">{t("segments")}</h3>
          {demoSegments.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={demoSegments}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="segment_label" stroke="#718096" fontSize={10} angle={-20} textAnchor="end" height={60} />
                <YAxis stroke="#718096" fontSize={11} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="patient_count" radius={[4, 4, 0, 0]}>
                  {demoSegments.map((seg, i) => (
                    <Cell key={i} fill={getSegmentHexColor(String(seg.segment_label ?? ""))} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-text-muted py-16 text-center">
              Patient segment distribution will appear here when the backend API is connected.
            </p>
          )}
        </motion.div>

        {/* Age Analysis */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card p-6">
          <h3 className="text-lg font-semibold text-text-primary mb-4">{t("ageAnalysis")}</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={demoAge}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="age_group" stroke="#718096" fontSize={12} />
              <YAxis stroke="#718096" fontSize={11} />
              <Tooltip {...tooltipStyle} />
              <Bar dataKey="hd_percentage" fill="#E74C3C" radius={[4, 4, 0, 0]} name="HD %" />
            </BarChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Disease Trends */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card p-6">
          <h3 className="text-lg font-semibold text-text-primary mb-4">{t("trends")}</h3>
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={demoTrends}>
              <defs>
                <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#E74C3C" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#E74C3C" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="year" stroke="#718096" fontSize={12} />
              <YAxis stroke="#718096" fontSize={11} />
              <Tooltip {...tooltipStyle} />
              <Area type="monotone" dataKey="hd_percentage" stroke="#E74C3C" fillOpacity={1} fill="url(#areaGrad)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Feature Importance */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card p-6 md:col-span-2">
          <h3 className="text-lg font-semibold text-text-primary mb-4">{t("featureImportance")}</h3>
          {demoFeatures.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={demoFeatures} layout="vertical" margin={{ left: 110 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis type="number" stroke="#718096" fontSize={11} />
                <YAxis type="category" dataKey="feature" stroke="#718096" fontSize={12} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="importance" fill="#3498DB" radius={[0, 4, 4, 0]}>
                  {demoFeatures.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-text-muted py-8 text-center">
              Verified SHAP feature importance will appear here after syncing final_verified_metrics.json and feature_importance_final.csv from the notebooks.
            </p>
          )}
        </motion.div>
      </div>

      {/* Model Performance */}
      <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card p-8 mt-6">
        <h3 className="text-lg font-semibold text-text-primary mb-6">{t("modelPerformance")}</h3>
        {perfMetrics.length > 0 ? (
          <>
            <p className="text-xs text-text-muted mb-4">
              {String(modelPerf?.model_name ?? "")} · Threshold: {(Number(modelPerf?.threshold ?? 0.5) * 100).toFixed(2)}%
            </p>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {perfMetrics.map((metric) => (
                <div key={metric.label} className="text-center p-4 rounded-xl bg-white/5">
                  <p className={`text-2xl font-bold ${metric.color}`}>{metric.value}</p>
                  <p className="text-xs text-text-muted mt-1">{metric.label}</p>
                </div>
              ))}
            </div>
          </>
        ) : (
          <p className="text-sm text-text-muted text-center py-6">
            Pending verified final test evaluation (run heart_disease_project.ipynb with RUN_FINAL_TEST = True and SYNC_TO_BACKEND = True).
          </p>
        )}
      </motion.div>
    </div>
  );
}
