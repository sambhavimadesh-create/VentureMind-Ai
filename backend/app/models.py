"""SQLAlchemy 2 ORM models matching db/schema.sql."""
from datetime import datetime, date, timezone
from typing import Any, Optional
from sqlalchemy import (
    Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    team_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, unique=True)
    industry: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    sector_id: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company_state: Mapped[str] = mapped_column(String(32), nullable=False, default="pre_launch")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    setups = relationship("CompanySetup", back_populates="company", cascade="all, delete-orphan")
    entries = relationship("BusinessEntry", back_populates="company", cascade="all, delete-orphan")


class CompanySetup(Base):
    __tablename__ = "company_setup"
    __table_args__ = (UniqueConstraint("company_id", "card_key", name="uq_company_card"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    card_key: Mapped[str] = mapped_column(String(64), nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    completion_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    company = relationship("Company", back_populates="setups")


class BusinessEntry(Base):
    __tablename__ = "business_entries"
    __table_args__ = (Index("idx_entries_company_created", "company_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    team: Mapped[str] = mapped_column(String(32), nullable=False)
    business_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    period_type: Mapped[str] = mapped_column(String(32), nullable=False, default="Monthly")
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    normalisation_factor: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    sales_revenue: Mapped[float] = mapped_column(Float, nullable=False)
    fixed_costs: Mapped[float] = mapped_column(Float, nullable=False)
    variable_costs: Mapped[float] = mapped_column(Float, nullable=False)
    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    production_cost_per_unit: Mapped[float] = mapped_column(Float, nullable=False)
    current_demand: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_demand: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    company = relationship("Company", back_populates="entries")
    derived = relationship("DerivedMetric", back_populates="entry", uselist=False, cascade="all, delete-orphan")


class DerivedMetric(Base):
    __tablename__ = "derived_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(Integer, ForeignKey("business_entries.id", ondelete="CASCADE"), nullable=False, unique=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    entry = relationship("BusinessEntry", back_populates="derived")


class Sector(Base):
    __tablename__ = "sectors"

    sector_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    gst_group_id: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    examples: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    business_model: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    considerations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    worksheet_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    profile_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Rule(Base):
    __tablename__ = "rules"
    __table_args__ = (
        Index("idx_rules_type_cat", "type", "category"),
        Index("idx_rules_sector", "sector_id"),
    )

    rule_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(128), nullable=False)
    authority_text: Mapped[str] = mapped_column(String(255), nullable=False)
    authority_type: Mapped[str] = mapped_column(String(32), nullable=False)
    sector_id: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    applies_to: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    required_inputs: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    formula_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    formula_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    direction: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    thr_warning: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    thr_high: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    thr_critical: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    message_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrective_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    financial_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    operational_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    field_link_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    priority_boost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    verification_status: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    effective_date: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    parse_status: Mapped[str] = mapped_column(String(32), nullable=False, default="parsed")
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="rulebook")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class NotificationTemplate(Base):
    __tablename__ = "notification_templates"
    __table_args__ = (UniqueConstraint("rule_id", "severity", name="uq_notif_rule_sev"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    financial_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    operational_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrective_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    display_conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Formula(Base):
    __tablename__ = "formulas"

    formula_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    expression: Mapped[str] = mapped_column(Text, nullable=False)
    variables_def: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    applicable_sector: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class MCVariable(Base):
    __tablename__ = "mc_variables"

    variable_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    applicable_sector: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    variable_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    input_source: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    fixed_or_uncertain: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    distribution: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    parameters: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    min_value: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    max_value: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    correlation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    related_rule_ids: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class RuleAssumption(Base):
    __tablename__ = "rule_assumptions"

    assumption_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    assumption_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    default_value_text: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    default_thr_warning: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    default_thr_high: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    default_thr_critical: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    configurable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class RuleEvaluation(Base):
    __tablename__ = "rule_evaluations"
    __table_args__ = (
        Index("idx_eval_entry", "entry_id"),
        Index("idx_eval_company_rule", "company_id", "rule_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(Integer, ForeignKey("business_entries.id", ondelete="CASCADE"), nullable=False)
    company_id: Mapped[int] = mapped_column(Integer, nullable=False)
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    actual_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    threshold_hit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class SimulationRun(Base):
    __tablename__ = "simulation_runs"
    __table_args__ = (Index("idx_sim_company_created", "company_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    entry_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    params: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    results: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    viability: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (Index("idx_alerts_company_status_created", "company_id", "status", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    entry_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    simulation_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    financial_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    operational_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrective_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    field_link: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    authority_type: Mapped[str] = mapped_column(String(32), nullable=False)
    priority_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="new")
    email_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    email_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class AppSetting(Base):
    __tablename__ = "app_settings"

    setting_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    setting_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    details: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
