"use client";

import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { motion } from "framer-motion";
import { useEffect, useState } from "react";

// ── CountUp Animation Hook ─────────────────────────────────
function useCountUp(target: number, duration: number = 2000, decimals: number = 0) {
  const [count, setCount] = useState(0);

  useEffect(() => {
    let start = 0;
    const increment = target / (duration / 16);
    const timer = setInterval(() => {
      start += increment;
      if (start >= target) {
        setCount(target);
        clearInterval(timer);
      } else {
        setCount(Number(start.toFixed(decimals)));
      }
    }, 16);
    return () => clearInterval(timer);
  }, [target, duration, decimals]);

  return count;
}

// ── Stat Card Component ────────────────────────────────────
function StatCard({
  value,
  label,
  suffix,
  decimals = 0,
}: {
  value: number;
  label: string;
  suffix?: string;
  decimals?: number;
}) {
  const count = useCountUp(value, 2500, decimals);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      className="glass-card p-6 text-center"
    >
      <p className="text-3xl font-bold gradient-text">
        {decimals > 0 ? count.toFixed(decimals) : count.toLocaleString()}
        {suffix}
      </p>
      <p className="text-sm text-text-muted mt-1">{label}</p>
    </motion.div>
  );
}

// ── Feature Card Component ─────────────────────────────────
function FeatureCard({
  icon,
  title,
  description,
  delay,
}: {
  icon: string;
  title: string;
  description: string;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ delay }}
      className="glass-card p-6 group cursor-pointer"
    >
      <span className="text-4xl mb-4 block">{icon}</span>
      <h3 className="text-lg font-semibold text-text-primary mb-2">{title}</h3>
      <p className="text-sm text-text-muted leading-relaxed">{description}</p>
    </motion.div>
  );
}

// ── Step Card Component ────────────────────────────────────
function StepCard({
  number,
  title,
  description,
  delay,
}: {
  number: string;
  title: string;
  description: string;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -30 }}
      whileInView={{ opacity: 1, x: 0 }}
      viewport={{ once: true }}
      transition={{ delay }}
      className="flex gap-4"
    >
      <div className="flex-shrink-0 w-12 h-12 rounded-full bg-primary/20 border border-primary/30 flex items-center justify-center">
        <span className="text-primary font-bold">{number}</span>
      </div>
      <div>
        <h3 className="font-semibold text-text-primary mb-1">{title}</h3>
        <p className="text-sm text-text-muted leading-relaxed">{description}</p>
      </div>
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// Landing Page
// ═══════════════════════════════════════════════════════════
export default function LandingPage() {
  const t = useTranslations();
  const locale = useLocale();

  return (
    <div className="overflow-hidden">
      {/* ── Hero Section ─────────────────────────────────────── */}
      <section className="relative min-h-[85vh] flex items-center justify-center px-4">
        {/* Background Gradient Orbs */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/10 rounded-full blur-3xl" />
          <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-accent/10 rounded-full blur-3xl" />
          <div className="absolute top-1/2 left-1/2 w-64 h-64 bg-critical/5 rounded-full blur-3xl" />
        </div>

        <div className="relative max-w-4xl mx-auto text-center">
          {/* Badge */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-medium border border-primary/30 bg-primary/10 text-primary">
              <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
              {t("hero.badge")}
            </span>
          </motion.div>

          {/* Title */}
          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.1 }}
            className="mt-6 text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-tight"
          >
            <span className="gradient-text">{t("hero.title")}</span>
          </motion.h1>

          {/* Subtitle */}
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="mt-6 text-lg text-text-secondary max-w-2xl mx-auto leading-relaxed"
          >
            {t("hero.subtitle")}
          </motion.p>

          {/* CTA Buttons */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
            className="mt-10 flex flex-col sm:flex-row gap-4 justify-center"
          >
            <Link
              href={`/${locale}/predict`}
              className="px-8 py-3.5 rounded-xl font-semibold bg-primary hover:bg-primary-dark text-white transition-all duration-300 shadow-lg shadow-primary/30 hover:shadow-primary/50 hover:scale-105"
            >
              {t("hero.cta_predict")} →
            </Link>
            <Link
              href={`/${locale}/dashboard`}
              className="px-8 py-3.5 rounded-xl font-semibold border border-border hover:border-accent/50 text-text-primary hover:bg-white/5 transition-all duration-300"
            >
              {t("hero.cta_dashboard")}
            </Link>
          </motion.div>
        </div>
      </section>

      {/* ── Stats Section ────────────────────────────────────── */}
      <section className="max-w-5xl mx-auto px-4 py-16">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard value={319795} label={t("stats.patients")} />
          <StatCard value={6} label={t("stats.models")} />
          <StatCard value={0.84} label={t("stats.roc_auc")} decimals={2} />
          <StatCard value={81} label={t("stats.recall")} suffix="%" />
        </div>
      </section>

      {/* ── Features Section ─────────────────────────────────── */}
      <section className="max-w-5xl mx-auto px-4 py-16">
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="text-center mb-12"
        >
          <h2 className="text-3xl font-bold gradient-text">
            {t("features.title")}
          </h2>
          <p className="mt-3 text-text-muted">{t("features.subtitle")}</p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <FeatureCard
            icon="🧠"
            title={t("features.ai_prediction.title")}
            description={t("features.ai_prediction.description")}
            delay={0}
          />
          <FeatureCard
            icon="🔍"
            title={t("features.shap.title")}
            description={t("features.shap.description")}
            delay={0.1}
          />
          <FeatureCard
            icon="🎯"
            title={t("features.clustering.title")}
            description={t("features.clustering.description")}
            delay={0.2}
          />
          <FeatureCard
            icon="📊"
            title={t("features.dashboard.title")}
            description={t("features.dashboard.description")}
            delay={0.3}
          />
        </div>
      </section>

      {/* ── How It Works Section ─────────────────────────────── */}
      <section className="max-w-3xl mx-auto px-4 py-16">
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="text-center mb-12"
        >
          <h2 className="text-3xl font-bold gradient-text">
            {t("howItWorks.title")}
          </h2>
        </motion.div>

        <div className="space-y-8">
          <StepCard
            number="1"
            title={t("howItWorks.step1.title")}
            description={t("howItWorks.step1.description")}
            delay={0}
          />
          <StepCard
            number="2"
            title={t("howItWorks.step2.title")}
            description={t("howItWorks.step2.description")}
            delay={0.1}
          />
          <StepCard
            number="3"
            title={t("howItWorks.step3.title")}
            description={t("howItWorks.step3.description")}
            delay={0.2}
          />
        </div>
      </section>

      {/* ── Tech Stack Section ───────────────────────────────── */}
      <section className="max-w-5xl mx-auto px-4 py-16">
        <div className="glass-card p-8 text-center">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-widest mb-6">
            Powered By
          </h3>
          <div className="flex flex-wrap justify-center gap-4">
            {[
              { name: "Python", emoji: "🐍" },
              { name: "FastAPI", emoji: "⚡" },
              { name: "Next.js", emoji: "▲" },
              { name: "PostgreSQL", emoji: "🐘" },
              { name: "LightGBM", emoji: "🌳" },
              { name: "SHAP", emoji: "🔬" },
              { name: "Tailwind CSS", emoji: "🎨" },
              { name: "Docker", emoji: "🐳" },
            ].map((tech) => (
              <motion.span
                key={tech.name}
                whileHover={{ scale: 1.05 }}
                className="px-4 py-2 rounded-xl border border-border bg-white/5 text-sm text-text-secondary hover:text-text-primary hover:border-accent/30 transition-all cursor-default"
              >
                {tech.emoji} {tech.name}
              </motion.span>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA Section ──────────────────────────────────────── */}
      <section className="max-w-4xl mx-auto px-4 py-20">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          className="relative rounded-2xl overflow-hidden"
        >
          {/* Gradient Background */}
          <div className="absolute inset-0 bg-gradient-to-r from-primary/20 via-accent/10 to-critical/20" />
          <div className="absolute inset-0 backdrop-blur-sm" />

          <div className="relative p-12 text-center">
            <h2 className="text-3xl font-bold text-text-primary mb-4">
              {t("cta.title")}
            </h2>
            <p className="text-text-secondary mb-8 max-w-xl mx-auto">
              {t("cta.subtitle")}
            </p>
            <Link
              href={`/${locale}/predict`}
              className="inline-flex px-8 py-4 rounded-xl font-semibold bg-primary hover:bg-primary-dark text-white transition-all duration-300 shadow-lg shadow-primary/30 hover:shadow-primary/50 hover:scale-105 text-lg"
            >
              {t("cta.button")}
            </Link>
          </div>
        </motion.div>
      </section>
    </div>
  );
}
