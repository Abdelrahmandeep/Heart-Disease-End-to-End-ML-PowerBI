"use client";

import { useLocale, useTranslations } from "next-intl";
import { motion } from "framer-motion";

export default function DocsPage() {
  const t = useTranslations();
  const locale = useLocale();

  const endpoints = [
    {
      method: "POST",
      path: "/api/auth/register",
      description: "Register a new user account",
      color: "bg-success/20 text-success",
    },
    {
      method: "POST",
      path: "/api/auth/login",
      description: "Login and receive JWT tokens",
      color: "bg-success/20 text-success",
    },
    {
      method: "GET",
      path: "/api/auth/me",
      description: "Get current user profile",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "POST",
      path: "/api/predict/",
      description: "Predict heart disease risk with SHAP explanations",
      color: "bg-success/20 text-success",
    },
    {
      method: "GET",
      path: "/api/predict/history",
      description: "Get prediction history",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/api/analytics/overview",
      description: "Dashboard KPI overview",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/api/analytics/segments",
      description: "K-Means patient segments",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/api/analytics/risk-distribution",
      description: "Risk tier distribution",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/api/analytics/geographic",
      description: "Geographic state-by-state analysis",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/api/analytics/model-performance",
      description: "ML model performance metrics",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/api/patients/",
      description: "List patients with filtering (Doctor/Admin only)",
      color: "bg-accent/20 text-accent",
    },
    {
      method: "GET",
      path: "/health",
      description: "API health check",
      color: "bg-accent/20 text-accent",
    },
  ];

  const pythonExample = `import requests

# Login
response = requests.post("http://localhost:8000/api/auth/login", json={
    "email": "doctor@hospital.com",
    "password": "password123"
})
token = response.json()["access_token"]

# Predict
headers = {"Authorization": f"Bearer {token}"}
prediction = requests.post("http://localhost:8000/api/predict/", 
    headers=headers,
    json={
        "age_category": "55-59",
        "sex": "Male",
        "race": "White",
        "bmi": 28.5,
        "gen_health": "Good",
        "physical_health": 5,
        "mental_health": 3,
        "sleep_time": 7,
        "diff_walking": "No",
        "stroke": "No",
        "diabetic": "No",
        "asthma": "No",
        "kidney_disease": "No",
        "skin_cancer": "No",
        "smoking": "Yes",
        "alcohol_drinking": "No",
        "physical_activity": "Yes"
    }
)
result = prediction.json()
print(f"Probability: {result['probability']}")
print(f"Diagnosis: {result['diagnosis']}")
print(f"Risk Score: {result['risk_score']}/10")`;

  return (
    <div className="max-w-5xl mx-auto px-4 py-16">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center mb-12"
      >
        <h1 className="text-4xl font-bold gradient-text mb-4">API Documentation</h1>
        <p className="text-text-secondary">
          Complete REST API reference for the Heart Disease Prediction system
        </p>
        <a
          href="http://localhost:8000/docs"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex mt-4 px-6 py-2.5 rounded-xl font-medium bg-accent/10 border border-accent/30 text-accent hover:bg-accent/20 transition"
        >
          Open Interactive Swagger UI →
        </a>
      </motion.div>

      {/* Base URL */}
      <div className="glass-card p-4 mb-8">
        <p className="text-sm text-text-muted mb-1">Base URL</p>
        <code className="text-primary font-mono">http://localhost:8000</code>
      </div>

      {/* Endpoints */}
      <div className="space-y-3 mb-16">
        <h2 className="text-xl font-bold text-text-primary mb-4">Endpoints</h2>
        {endpoints.map((ep, index) => (
          <motion.div
            key={ep.path}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.05 }}
            className="glass-card p-4 flex items-center gap-4"
          >
            <span
              className={`px-2.5 py-1 rounded-md text-xs font-bold font-mono ${ep.color}`}
            >
              {ep.method}
            </span>
            <code className="text-sm text-text-primary font-mono flex-1">
              {ep.path}
            </code>
            <span className="text-sm text-text-muted hidden sm:inline">
              {ep.description}
            </span>
          </motion.div>
        ))}
      </div>

      {/* Code Example */}
      <div className="mb-16">
        <h2 className="text-xl font-bold text-text-primary mb-4">
          Python Example
        </h2>
        <div className="glass-card p-6 overflow-x-auto">
          <pre className="text-sm text-text-secondary font-mono whitespace-pre">
            {pythonExample}
          </pre>
        </div>
      </div>

      {/* Auth Info */}
      <div className="glass-card p-6">
        <h2 className="text-xl font-bold text-text-primary mb-4">
          Authentication
        </h2>
        <div className="space-y-3 text-sm text-text-secondary">
          <p>
            The API uses <strong>JWT Bearer tokens</strong> for authentication.
          </p>
          <p>
            1. Register an account via <code className="text-primary">/api/auth/register</code>
          </p>
          <p>
            2. Login via <code className="text-primary">/api/auth/login</code> to receive tokens
          </p>
          <p>
            3. Include the token in all requests:{" "}
            <code className="text-primary">Authorization: Bearer {"<token>"}</code>
          </p>
          <p className="text-text-muted mt-4">
            Access tokens expire after 60 minutes. Use the refresh token to get
            a new access token.
          </p>
        </div>
      </div>
    </div>
  );
}
