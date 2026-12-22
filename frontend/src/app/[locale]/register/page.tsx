"use client";

import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { motion } from "framer-motion";
import { useState } from "react";
import { authAPI } from "@/lib/api";

export default function RegisterPage() {
  const t = useTranslations("auth");
  const locale = useLocale();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    confirmPassword: "",
    role: "patient",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    setLoading(true);
    try {
      await authAPI.register({
        email: form.email,
        password: form.password,
        full_name: form.full_name,
        role: form.role,
      });
      // Auto-login after registration
      const loginRes = await authAPI.login({
        email: form.email,
        password: form.password,
      });
      localStorage.setItem("access_token", loginRes.data.access_token);
      localStorage.setItem("refresh_token", loginRes.data.refresh_token);
      window.location.href = `/${locale}/predict`;
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setError(error.response?.data?.detail || "Registration failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="glass-card p-8">
          <div className="text-center mb-8">
            <span className="text-4xl mb-4 block">🫀</span>
            <h1 className="text-2xl font-bold text-text-primary">
              {t("registerTitle")}
            </h1>
            <p className="text-sm text-text-muted mt-2">{t("registerSubtitle")}</p>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-lg bg-danger/10 border border-danger/30 text-danger text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">
                {t("fullName")}
              </label>
              <input
                type="text"
                name="full_name"
                value={form.full_name}
                onChange={handleChange}
                required
                className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none text-text-primary placeholder:text-text-muted transition"
                placeholder="Dr. Ahmed"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">
                {t("email")}
              </label>
              <input
                type="email"
                name="email"
                value={form.email}
                onChange={handleChange}
                required
                className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none text-text-primary placeholder:text-text-muted transition"
                placeholder="doctor@hospital.com"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">
                {t("role")}
              </label>
              <select
                name="role"
                value={form.role}
                onChange={handleChange}
                className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none text-text-primary transition"
              >
                <option value="patient" className="bg-bg-primary">{t("patient")}</option>
                <option value="doctor" className="bg-bg-primary">{t("doctor")}</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">
                {t("password")}
              </label>
              <input
                type="password"
                name="password"
                value={form.password}
                onChange={handleChange}
                required
                minLength={8}
                className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none text-text-primary placeholder:text-text-muted transition"
                placeholder="••••••••"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5">
                {t("confirmPassword")}
              </label>
              <input
                type="password"
                name="confirmPassword"
                value={form.confirmPassword}
                onChange={handleChange}
                required
                minLength={8}
                className="w-full px-4 py-3 rounded-xl bg-white/5 border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none text-text-primary placeholder:text-text-muted transition"
                placeholder="••••••••"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl font-semibold bg-primary hover:bg-primary-dark text-white transition-all duration-300 shadow-lg shadow-primary/20 hover:shadow-primary/40 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? "..." : t("signUp")}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-text-muted">
            {t("hasAccount")}{" "}
            <Link
              href={`/${locale}/login`}
              className="text-primary hover:text-primary-light font-medium"
            >
              {t("signIn")}
            </Link>
          </p>
        </div>
      </motion.div>
    </div>
  );
}
