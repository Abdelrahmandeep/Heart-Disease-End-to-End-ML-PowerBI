"use client";

import { useTranslations } from "next-intl";
import { motion } from "framer-motion";

const teamMembers = [
  {
    key: "abdelrahman",
    emoji: "🧠",
    color: "from-primary/20 to-primary/5",
    border: "border-primary/30",
  },
];

const techStack = [
  { name: "Python", category: "Backend", icon: "🐍" },
  { name: "FastAPI", category: "Backend", icon: "⚡" },
  { name: "LightGBM", category: "ML", icon: "🌳" },
  { name: "SHAP", category: "ML", icon: "🔬" },
  { name: "Optuna", category: "ML", icon: "🎯" },
  { name: "scikit-learn", category: "ML", icon: "📊" },
  { name: "Next.js", category: "Frontend", icon: "▲" },
  { name: "Tailwind CSS", category: "Frontend", icon: "🎨" },
  { name: "PostgreSQL", category: "Database", icon: "🐘" },
  { name: "SQL Server", category: "Database", icon: "🗄️" },
  { name: "Power BI", category: "Analytics", icon: "📈" },
  { name: "Docker", category: "DevOps", icon: "🐳" },
];

export default function AboutPage() {
  const t = useTranslations("about");

  return (
    <div className="max-w-5xl mx-auto px-4 py-16">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center mb-16"
      >
        <h1 className="text-4xl font-bold gradient-text mb-4">{t("title")}</h1>
        <p className="text-text-secondary text-lg">{t("subtitle")}</p>
      </motion.div>

      {/* Team Members */}
      <div className="flex justify-center mb-20">
        {teamMembers.map((member, index) => (
          <motion.div
            key={member.key}
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.15 }}
            className={`glass-card p-8 text-center group border ${member.border} w-full max-w-sm`}
          >
            <div
              className={`w-20 h-20 rounded-full bg-gradient-to-br ${member.color} flex items-center justify-center mx-auto mb-4 text-4xl group-hover:scale-110 transition-transform duration-300`}
            >
              {member.emoji}
            </div>
            <h3 className="text-lg font-bold text-text-primary mb-1">
              {t(`team.${member.key}.name`)}
            </h3>
            <p className="text-sm text-text-muted">{t(`team.${member.key}.role`)}</p>
          </motion.div>
        ))}
      </div>

      {/* Project Overview */}
      <motion.div
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        className="glass-card p-8 mb-16"
      >
        <h2 className="text-2xl font-bold text-text-primary mb-6">
          {t("projectStory")}
        </h2>
        <div className="space-y-4 text-text-secondary leading-relaxed">
          <p>
            This project is a comprehensive graduation project for DEPI 2026,
            focused on building an end-to-end medical decision support system
            for heart disease prediction. We analyzed <strong>319,795 patients</strong>{" "}
            from the CDC BRFSS 2020 dataset.
          </p>
          <p>
            Our approach combines <strong>Supervised ML</strong> (7 benchmarked models
            tuned with Optuna using leak-free group-aware validation, probability
            calibration, and parsimony selection — live verified metrics are shown on
            the Dashboard), <strong>Unsupervised Learning</strong> (train-only K-Means
            clustering into 5 patient segments), and <strong>Data Engineering</strong>{" "}
            (Star Schema with 6 dimension tables) — all integrated into this
            interactive web platform.
          </p>
          <p>
            The system uses <strong>Explainable AI (SHAP)</strong> to provide
            transparent, doctor-friendly explanations for every prediction,
            ensuring trust and clinical adoption.
          </p>
        </div>
      </motion.div>

      {/* Tech Stack */}
      <motion.div
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
      >
        <h2 className="text-2xl font-bold text-text-primary mb-8 text-center">
          {t("techStack")}
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
          {techStack.map((tech, index) => (
            <motion.div
              key={tech.name}
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.05 }}
              whileHover={{ scale: 1.05 }}
              className="glass-card p-4 text-center cursor-default"
            >
              <span className="text-2xl block mb-2">{tech.icon}</span>
              <p className="text-sm font-medium text-text-primary">{tech.name}</p>
              <p className="text-xs text-text-muted">{tech.category}</p>
            </motion.div>
          ))}
        </div>
      </motion.div>

      {/* Dataset Info */}
      <motion.div
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        className="mt-16 glass-card p-8"
      >
        <h2 className="text-2xl font-bold text-text-primary mb-4">Dataset</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: "Source", value: "CDC BRFSS 2020" },
            { label: "Patients", value: "319,795" },
            { label: "Split", value: "70 / 15 / 15 (grouped)" },
            { label: "Imbalance Ratio", value: "1:10.7" },
          ].map((item) => (
            <div key={item.label} className="text-center">
              <p className="text-lg font-bold gradient-text">{item.value}</p>
              <p className="text-xs text-text-muted">{item.label}</p>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  );
}
