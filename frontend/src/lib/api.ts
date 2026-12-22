import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

// ── Request Interceptor: Attach JWT Token ──────────────────
api.interceptors.request.use(
  (config) => {
    if (typeof window !== "undefined") {
      const token = localStorage.getItem("access_token");
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ── Response Interceptor: Handle 401 ───────────────────────
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
      // Redirect to login if not already there
      if (!window.location.pathname.includes("/login")) {
        window.location.href = "/en/login";
      }
    }
    return Promise.reject(error);
  }
);

// ═══════════════════════════════════════════════════════════
// API Functions
// ═══════════════════════════════════════════════════════════

// ── Auth ───────────────────────────────────────────────────
export const authAPI = {
  register: (data: { email: string; password: string; full_name: string; role: string }) =>
    api.post("/api/auth/register", data),

  login: (data: { email: string; password: string }) =>
    api.post("/api/auth/login", data),

  getMe: () => api.get("/api/auth/me"),

  updateMe: (data: { full_name?: string; email?: string }) =>
    api.put("/api/auth/me", data),
};

// ── Predictions ────────────────────────────────────────────
export const predictAPI = {
  predict: (patientData: Record<string, unknown>) =>
    api.post("/api/predict/", patientData),

  getHistory: (limit = 20, offset = 0) =>
    api.get(`/api/predict/history?limit=${limit}&offset=${offset}`),

  getDetail: (id: number) =>
    api.get(`/api/predict/${id}`),
};

// ── Analytics ──────────────────────────────────────────────
export const analyticsAPI = {
  getOverview: () => api.get("/api/analytics/overview"),
  getSegments: () => api.get("/api/analytics/segments"),
  getRiskDistribution: () => api.get("/api/analytics/risk-distribution"),
  getAgeAnalysis: () => api.get("/api/analytics/age-analysis"),
  getGeographic: () => api.get("/api/analytics/geographic"),
  getTrends: () => api.get("/api/analytics/trends"),
  getModelPerformance: () => api.get("/api/analytics/model-performance"),
  getFeatureImportance: () => api.get("/api/analytics/feature-importance"),
};

// ── Patients ───────────────────────────────────────────────
export const patientsAPI = {
  list: (params?: {
    search?: string;
    age_group?: string;
    risk_tier?: string;
    segment?: number;
    limit?: number;
    offset?: number;
  }) => api.get("/api/patients/", { params }),

  getDetail: (patientId: string) =>
    api.get(`/api/patients/${patientId}`),
};

// ── Health ─────────────────────────────────────────────────
export const healthAPI = {
  check: () => api.get("/health"),
};

export default api;
