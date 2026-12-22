"""
Seed Data Script — Load Star Schema data from Excel into PostgreSQL
====================================================================
Reads heart_disease_star_schema_v2.xlsx and populates all dimension
and fact tables in PostgreSQL.

Usage:
    python database/seed_data.py
"""

import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

# ── Configuration ───────────────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://admin:heartdisease2026@localhost:5432/heart_disease_db",
)

# Path to the star schema Excel file
EXCEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "Machine Learning", "data", "heart_disease_star_schema_v2.xlsx",
)


def load_excel_sheets(path: str) -> dict[str, pd.DataFrame]:
    """Load all sheets from the star schema Excel file."""
    print(f"📖 Reading Excel file: {path}")
    print("   (This may take a minute for large files...)")

    xl = pd.ExcelFile(path)
    sheets = {}
    for sheet_name in xl.sheet_names:
        print(f"   → Loading sheet: {sheet_name}")
        sheets[sheet_name] = pd.read_excel(xl, sheet_name=sheet_name)
    return sheets


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names to snake_case for PostgreSQL."""
    df.columns = [
        col.strip()
        .replace(" ", "_")
        .replace("(", "")
        .replace(")", "")
        .lower()
        for col in df.columns
    ]
    return df


def seed_dimension_table(
    engine, df: pd.DataFrame, table_name: str, key_col: str
):
    """Insert data into a dimension table, skipping duplicates."""
    df = normalize_columns(df.copy())
    print(f"\n📊 Seeding {table_name} ({len(df)} rows)...")

    # Drop duplicates based on primary key
    if key_col in df.columns:
        df = df.drop_duplicates(subset=[key_col])

    try:
        df.to_sql(
            table_name,
            engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=5000,
        )
        print(f"   ✅ {table_name}: {len(df)} rows inserted")
    except Exception as e:
        print(f"   ⚠️  {table_name}: Error - {e}")
        # Try row by row for partial insert
        success = 0
        for _, row in df.iterrows():
            try:
                row.to_frame().T.to_sql(
                    table_name, engine, if_exists="append", index=False
                )
                success += 1
            except Exception:
                pass
        print(f"   ↳ Inserted {success}/{len(df)} rows (skipped duplicates)")


def seed_fact_table(engine, df: pd.DataFrame):
    """Insert data into the fact_diagnosis table."""
    df = normalize_columns(df.copy())
    print(f"\n📊 Seeding fact_diagnosis ({len(df)} rows)...")

    # Rename columns to match PostgreSQL schema
    column_map = {
        "patientid": "patient_id",
        "heartdisease": "heart_disease",
        "risk_score": "risk_score",
        "risk_tier": "risk_tier",
        "ml_probability": "ml_probability",
        "ml_prediction": "ml_prediction",
        "patient_segment": "patient_segment",
        "patient_segment_label": "patient_segment_label",
        "state": "state",
        "dateid": "date_id",
    }

    # Only keep columns that exist
    available_cols = {k: v for k, v in column_map.items() if k in df.columns}
    df = df.rename(columns=available_cols)

    # Keep only columns that match the schema
    valid_cols = [
        "patient_id", "heart_disease", "risk_score", "risk_tier",
        "ml_probability", "ml_prediction", "patient_segment",
        "patient_segment_label", "state", "date_id",
    ]
    df = df[[c for c in valid_cols if c in df.columns]]

    # Drop duplicates
    if "patient_id" in df.columns:
        df = df.drop_duplicates(subset=["patient_id"])

    try:
        df.to_sql(
            "fact_diagnosis",
            engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=5000,
        )
        print(f"   ✅ fact_diagnosis: {len(df)} rows inserted")
    except Exception as e:
        print(f"   ⚠️  fact_diagnosis: Error - {e}")


def main():
    """Main seeding function."""
    print("=" * 60)
    print("🫀 Heart Disease Database — Seed Script")
    print("=" * 60)

    # Check Excel file exists
    if not os.path.exists(EXCEL_PATH):
        print(f"\n❌ Excel file not found: {EXCEL_PATH}")
        print("   Please ensure heart_disease_star_schema_v2.xlsx is in Machine Learning/data/")
        sys.exit(1)

    # Connect to database
    print(f"\n🔌 Connecting to: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else DATABASE_URL}")
    engine = create_engine(DATABASE_URL)

    # Test connection
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("   ✅ Database connected!")
    except Exception as e:
        print(f"   ❌ Connection failed: {e}")
        sys.exit(1)

    # Load Excel data
    sheets = load_excel_sheets(EXCEL_PATH)
    print(f"\n📋 Found {len(sheets)} sheets: {list(sheets.keys())}")

    # Map sheet names to table names and seed
    sheet_table_map = {
        "dim_Patients": ("dim_patients", "PatientID"),
        "dim_Lifestyle": ("dim_lifestyle", "PatientID"),
        "dim_HealthStatus": ("dim_health_status", "PatientID"),
        "dim_Conditions": ("dim_conditions", "PatientID"),
        "dim_Geography": ("dim_geography", "State"),
        "dim_Date": ("dim_date", "DateID"),
    }

    # Seed dimension tables first
    for sheet_name, (table_name, key_col) in sheet_table_map.items():
        if sheet_name in sheets:
            df = sheets[sheet_name]
            df = normalize_columns(df)
            key_col_normalized = key_col.lower()
            seed_dimension_table(engine, df, table_name, key_col_normalized)
        else:
            print(f"\n⚠️  Sheet '{sheet_name}' not found in Excel file")

    # Seed fact table
    fact_sheet = "fact_Diagnosis"
    if fact_sheet in sheets:
        seed_fact_table(engine, sheets[fact_sheet])
    else:
        # Try alternative names
        for name in sheets:
            if "fact" in name.lower():
                seed_fact_table(engine, sheets[name])
                break

    # Print summary
    print("\n" + "=" * 60)
    print("✅ Seeding complete! Summary:")
    with engine.connect() as conn:
        for table in [
            "dim_patients", "dim_lifestyle", "dim_health_status",
            "dim_conditions", "dim_geography", "dim_date", "fact_diagnosis",
        ]:
            try:
                result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.scalar()
                print(f"   📊 {table}: {count:,} rows")
            except Exception:
                print(f"   ⚠️  {table}: table not found")
    print("=" * 60)


if __name__ == "__main__":
    main()
