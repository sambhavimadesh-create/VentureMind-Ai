"""Pydantic v2 request and response schemas for VentureMind AI."""
from datetime import date, datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class FieldError(BaseModel):
    field: str
    message: str


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    team_code: Optional[str] = Field(default=None, max_length=32)
    industry: Optional[str] = Field(default=None, max_length=120)
    location: Optional[str] = Field(default=None, max_length=255)
    company_state: Literal["pre_launch", "launched"] = "pre_launch"


class CompanyUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    team_code: Optional[str] = Field(default=None, max_length=32)
    industry: Optional[str] = Field(default=None, max_length=120)
    location: Optional[str] = Field(default=None, max_length=255)
    company_state: Optional[Literal["pre_launch", "launched"]] = None


class CompanyOut(BaseModel):
    id: int
    name: str
    team_code: Optional[str] = None
    industry: Optional[str] = None
    sector_id: Optional[str] = None
    location: Optional[str] = None
    company_state: str
    setup_progress_pct: float = 0.0
    simulation_ready: bool = False
    created_at: datetime
    updated_at: datetime


class SetupCardUpdate(BaseModel):
    card_key: Literal[
        "company_details",
        "financial_details",
        "market_research",
        "operations",
        "inventory",
        "team_attendance",
    ]
    data: dict[str, Any]


class EntryPayload(BaseModel):
    # Section 1 - Team & Business
    team: Optional[str] = None
    business_name: Optional[str] = None
    industry: Optional[str] = None
    period_type: Optional[str] = "Monthly"
    period_start: Optional[date] = None
    period_end: Optional[date] = None

    # Section 2 - Sales & Revenue
    units_sold: Optional[int] = None
    sales_revenue: Optional[float] = None
    orders_received: Optional[int] = None
    orders_cancelled: Optional[int] = None
    orders_returned: Optional[int] = None
    discount_pct: Optional[float] = None
    revenue_online: Optional[float] = None
    revenue_offline: Optional[float] = None

    # Section 3 - Customer Demand
    current_demand: Optional[int] = None
    expected_demand: Optional[int] = None
    customer_enquiries: Optional[int] = None
    new_customers: Optional[int] = None
    repeat_customers: Optional[int] = None
    avg_orders_per_customer: Optional[float] = None
    retention_rate_pct: Optional[float] = None
    complaints: Optional[int] = None
    satisfaction_score: Optional[float] = None

    # Section 4 - Inventory & Supply (optional)
    raw_material_purchased_qty: Optional[float] = None
    purchase_cost: Optional[float] = None
    inventory_value: Optional[float] = None
    stock_consumed_qty: Optional[float] = None
    stock_wasted_qty: Optional[float] = None
    supplier_cost_change_pct: Optional[float] = None
    supplier_delay_days: Optional[int] = None
    stock_shortage_qty: Optional[float] = None
    expected_raw_material_cost: Optional[float] = None

    # Section 5 - Operational Expenses
    fixed_costs: Optional[float] = None
    variable_costs: Optional[float] = None
    salaries: Optional[float] = None
    rent: Optional[float] = None
    utilities: Optional[float] = None
    delivery_expenses: Optional[float] = None
    packaging_costs: Optional[float] = None
    maintenance: Optional[float] = None
    other_opex: Optional[float] = None

    # Section 6 - Marketing (optional)
    marketing_spend: Optional[float] = None
    social_ads_cost: Optional[float] = None
    influencer_cost: Optional[float] = None
    promo_discounts: Optional[float] = None
    campaigns_count: Optional[int] = None
    customers_from_campaigns: Optional[int] = None
    campaign_conversion_pct: Optional[float] = None

    # Section 7 - Pricing
    current_price: Optional[float] = None
    production_cost_per_unit: Optional[float] = None
    previous_price: Optional[float] = None
    proposed_price: Optional[float] = None
    competitor_avg_price: Optional[float] = None

    model_config = {"extra": "allow"}


class SimulationParams(BaseModel):
    horizon_months: Literal[12, 24, 36] = 36
    num_runs: int = Field(default=10000, ge=1000, le=50000)
    annual_growth_rate_pct: Optional[float] = Field(default=None, ge=-50.0, le=100.0)
    market_uncertainty_pct: float = Field(default=20.0, ge=5.0, le=60.0)
    demand_multiplier_pct: float = Field(default=100.0, ge=50.0, le=150.0)
    marketing_budget: Optional[float] = Field(default=None, ge=0.0)
    supply_cost_change_pct: float = Field(default=0.0, ge=-30.0, le=50.0)
    competitor_cut_pct: float = Field(default=0.0, ge=0.0, le=30.0)
    available_capital: Optional[float] = Field(default=None, ge=0.0)
    selling_price: Optional[float] = Field(default=None, ge=0.01)
    use_proposed_price: bool = False
    random_seed: Optional[int] = None


class SimulationRequest(BaseModel):
    company_id: int
    entry_id: Optional[int] = None
    params: SimulationParams = Field(default_factory=SimulationParams)


class RuleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    type: Literal["government", "company"]
    category: str = Field(min_length=2, max_length=128)
    input_metric: str = Field(min_length=1, max_length=64)
    direction: Literal["min", "max"]
    thr_warning: float
    thr_high: float
    thr_critical: float
    message_template: str = Field(min_length=2)
    corrective_action: str = Field(default="Review metric and take corrective steps.")
    priority_boost: int = Field(default=0, ge=0, le=3)
    sector_id: Optional[str] = None


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    thr_warning: Optional[float] = None
    thr_high: Optional[float] = None
    thr_critical: Optional[float] = None
    message_template: Optional[str] = None
    corrective_action: Optional[str] = None
    priority_boost: Optional[int] = Field(default=None, ge=0, le=3)
    is_active: Optional[bool] = None


class SettingsUpdate(BaseModel):
    alert_email_to: Optional[str] = None
    email_min_severity: Optional[Literal["WARNING", "HIGH", "CRITICAL"]] = None
    default_ai_provider: Optional[Literal["chatgpt", "gemini", "claude", "ideabuddy"]] = None
    ideabuddy_url: Optional[str] = None


class AIPromptRequest(BaseModel):
    company_id: int
    simulation_id: Optional[int] = None
