-- ============================================================
-- PostgreSQL Initialization Script
-- Heart Disease Prediction — Star Schema + App Tables
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 1. Dimension Tables (Star Schema)
-- ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS dim_patients (
    patient_id   VARCHAR(20) PRIMARY KEY,
    sex          VARCHAR(10),
    age_category VARCHAR(20),
    age_numeric  REAL,
    age_group    VARCHAR(20),
    race         VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_lifestyle (
    patient_id        VARCHAR(20) PRIMARY KEY,
    smoking           VARCHAR(5),
    alcohol_drinking  VARCHAR(5),
    physical_activity VARCHAR(5),
    lifestyle_score   REAL,
    lifestyle_category VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS dim_health_status (
    patient_id      VARCHAR(20) PRIMARY KEY,
    bmi             REAL,
    bmi_category    VARCHAR(30),
    bmi_risk        VARCHAR(20),
    gen_health      VARCHAR(20),
    health_score    REAL,
    physical_health REAL,
    mental_health   REAL,
    sleep_time      REAL,
    sleep_quality   VARCHAR(20),
    diff_walking    VARCHAR(5)
);

CREATE TABLE IF NOT EXISTS dim_conditions (
    patient_id        VARCHAR(20) PRIMARY KEY,
    stroke            VARCHAR(5),
    diabetic          VARCHAR(30),
    diabetic_binary   VARCHAR(5),
    asthma            VARCHAR(5),
    kidney_disease    VARCHAR(5),
    skin_cancer       VARCHAR(5),
    comorbidity_count INTEGER,
    comorbidity_level VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS dim_geography (
    state               VARCHAR(5) PRIMARY KEY,
    state_name          VARCHAR(50),
    region              VARCHAR(20),
    population_millions REAL,
    hd_prevalence       REAL,
    obesity_rate        REAL,
    smoking_rate        REAL,
    poverty_rate        REAL,
    health_rank         INTEGER
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_id  INTEGER PRIMARY KEY,
    year     INTEGER,
    quarter  INTEGER,
    month    INTEGER,
    season   VARCHAR(10)
);

-- ────────────────────────────────────────────────────────────
-- 2. Fact Table
-- ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS fact_diagnosis (
    patient_id           VARCHAR(20) PRIMARY KEY REFERENCES dim_patients(patient_id),
    heart_disease        INTEGER,
    risk_score           REAL,
    risk_tier            VARCHAR(20),
    ml_probability       REAL,
    ml_prediction        INTEGER,
    patient_segment      INTEGER,
    patient_segment_label VARCHAR(50),
    state                VARCHAR(5) REFERENCES dim_geography(state),
    date_id              INTEGER REFERENCES dim_date(date_id)
);

-- ────────────────────────────────────────────────────────────
-- 3. Application Tables
-- ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(255) NOT NULL,
    role          VARCHAR(20) NOT NULL DEFAULT 'patient',
    is_active     BOOLEAN DEFAULT TRUE,
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    updated_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS predictions (
    id                    SERIAL PRIMARY KEY,
    user_id               INTEGER REFERENCES users(id),
    input_data            JSONB NOT NULL,
    probability           REAL NOT NULL,
    prediction            INTEGER NOT NULL,
    risk_score            REAL,
    risk_tier             VARCHAR(20),
    patient_segment       INTEGER,
    patient_segment_label VARCHAR(50),
    shap_values           JSONB,
    model_version         VARCHAR(20) DEFAULT 'v2',
    created_at            TIMESTAMPTZ DEFAULT NOW()
);

-- ────────────────────────────────────────────────────────────
-- 4. Indexes for Performance
-- ────────────────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_predictions_user_id ON predictions(user_id);
CREATE INDEX IF NOT EXISTS idx_predictions_created_at ON predictions(created_at);
CREATE INDEX IF NOT EXISTS idx_fact_state ON fact_diagnosis(state);
CREATE INDEX IF NOT EXISTS idx_fact_date_id ON fact_diagnosis(date_id);
CREATE INDEX IF NOT EXISTS idx_fact_risk_tier ON fact_diagnosis(risk_tier);
CREATE INDEX IF NOT EXISTS idx_fact_segment ON fact_diagnosis(patient_segment);
CREATE INDEX IF NOT EXISTS idx_dim_patients_age_group ON dim_patients(age_group);

-- ────────────────────────────────────────────────────────────
-- Done!
-- ────────────────────────────────────────────────────────────
