"""initial schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-08-29

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Dimension Tables ──────────────────────────────────────
    op.create_table(
        'dim_patients',
        sa.Column('patient_id', sa.String(length=20), primary_key=True),
        sa.Column('sex', sa.String(length=10), nullable=True),
        sa.Column('age_category', sa.String(length=20), nullable=True),
        sa.Column('age_numeric', sa.Float(), nullable=True),
        sa.Column('age_group', sa.String(length=20), nullable=True),
        sa.Column('race', sa.String(length=50), nullable=True),
    )

    op.create_table(
        'dim_lifestyle',
        sa.Column('patient_id', sa.String(length=20), primary_key=True),
        sa.Column('smoking', sa.String(length=5), nullable=True),
        sa.Column('alcohol_drinking', sa.String(length=5), nullable=True),
        sa.Column('physical_activity', sa.String(length=5), nullable=True),
        sa.Column('lifestyle_score', sa.Float(), nullable=True),
        sa.Column('lifestyle_category', sa.String(length=20), nullable=True),
    )

    op.create_table(
        'dim_health_status',
        sa.Column('patient_id', sa.String(length=20), primary_key=True),
        sa.Column('bmi', sa.Float(), nullable=True),
        sa.Column('bmi_category', sa.String(length=30), nullable=True),
        sa.Column('bmi_risk', sa.String(length=20), nullable=True),
        sa.Column('gen_health', sa.String(length=20), nullable=True),
        sa.Column('health_score', sa.Float(), nullable=True),
        sa.Column('physical_health', sa.Float(), nullable=True),
        sa.Column('mental_health', sa.Float(), nullable=True),
        sa.Column('sleep_time', sa.Float(), nullable=True),
        sa.Column('sleep_quality', sa.String(length=20), nullable=True),
        sa.Column('diff_walking', sa.String(length=5), nullable=True),
    )

    op.create_table(
        'dim_conditions',
        sa.Column('patient_id', sa.String(length=20), primary_key=True),
        sa.Column('stroke', sa.String(length=5), nullable=True),
        sa.Column('diabetic', sa.String(length=30), nullable=True),
        sa.Column('diabetic_binary', sa.String(length=5), nullable=True),
        sa.Column('asthma', sa.String(length=5), nullable=True),
        sa.Column('kidney_disease', sa.String(length=5), nullable=True),
        sa.Column('skin_cancer', sa.String(length=5), nullable=True),
        sa.Column('comorbidity_count', sa.Integer(), nullable=True),
        sa.Column('comorbidity_level', sa.String(length=20), nullable=True),
    )

    op.create_table(
        'dim_geography',
        sa.Column('state', sa.String(length=5), primary_key=True),
        sa.Column('state_name', sa.String(length=50), nullable=True),
        sa.Column('region', sa.String(length=20), nullable=True),
        sa.Column('population_millions', sa.Float(), nullable=True),
        sa.Column('hd_prevalence', sa.Float(), nullable=True),
        sa.Column('obesity_rate', sa.Float(), nullable=True),
        sa.Column('smoking_rate', sa.Float(), nullable=True),
        sa.Column('poverty_rate', sa.Float(), nullable=True),
        sa.Column('health_rank', sa.Integer(), nullable=True),
    )

    op.create_table(
        'dim_date',
        sa.Column('date_id', sa.Integer(), primary_key=True),
        sa.Column('year', sa.Integer(), nullable=True),
        sa.Column('quarter', sa.Integer(), nullable=True),
        sa.Column('month', sa.Integer(), nullable=True),
        sa.Column('season', sa.String(length=10), nullable=True),
    )

    # ── Fact Table ────────────────────────────────────────────
    op.create_table(
        'fact_diagnosis',
        sa.Column('patient_id', sa.String(length=20), sa.ForeignKey('dim_patients.patient_id'), primary_key=True),
        sa.Column('heart_disease', sa.Integer(), nullable=True),
        sa.Column('risk_score', sa.Float(), nullable=True),
        sa.Column('risk_tier', sa.String(length=20), nullable=True),
        sa.Column('ml_probability', sa.Float(), nullable=True),
        sa.Column('ml_prediction', sa.Integer(), nullable=True),
        sa.Column('patient_segment', sa.Integer(), nullable=True),
        sa.Column('patient_segment_label', sa.String(length=50), nullable=True),
        sa.Column('state', sa.String(length=5), sa.ForeignKey('dim_geography.state'), nullable=True),
        sa.Column('date_id', sa.Integer(), sa.ForeignKey('dim_date.date_id'), nullable=True),
    )

    # ── Users & Predictions ───────────────────────────────────
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('email', sa.String(length=255), unique=True, nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False, server_default='patient'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    op.create_table(
        'predictions',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('input_data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('probability', sa.Float(), nullable=False),
        sa.Column('prediction', sa.Integer(), nullable=False),
        sa.Column('risk_score', sa.Float(), nullable=True),
        sa.Column('risk_tier', sa.String(length=20), nullable=True),
        sa.Column('patient_segment', sa.Integer(), nullable=True),
        sa.Column('patient_segment_label', sa.String(length=50), nullable=True),
        sa.Column('shap_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('model_version', sa.String(length=20), server_default='v2'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # ── Indexes ───────────────────────────────────────────────
    op.create_index('idx_users_email', 'users', ['email'])
    op.create_index('idx_predictions_user_id', 'predictions', ['user_id'])
    op.create_index('idx_fact_state', 'fact_diagnosis', ['state'])
    op.create_index('idx_fact_risk_tier', 'fact_diagnosis', ['risk_tier'])
    op.create_index('idx_fact_segment', 'fact_diagnosis', ['patient_segment'])


def downgrade() -> None:
    op.drop_table('predictions')
    op.drop_table('users')
    op.drop_table('fact_diagnosis')
    op.drop_table('dim_date')
    op.drop_table('dim_geography')
    op.drop_table('dim_conditions')
    op.drop_table('dim_health_status')
    op.drop_table('dim_lifestyle')
    op.drop_table('dim_patients')
