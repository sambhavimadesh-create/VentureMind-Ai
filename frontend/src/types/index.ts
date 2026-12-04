export interface Company {
  id: number;
  name: string;
  team_code: string | null;
  industry: string | null;
  sector_id: string | null;
  location: string | null;
  company_state: 'pre_launch' | 'launched';
  setup_progress_pct: number;
  simulation_ready: boolean;
  open_alerts_count: number;
  latest_entry_id: number | null;
  latest_viability: number | null;
  created_at: string;
  updated_at: string;
}

export interface SetupCard {
  card_key: string;
  title: string;
  description: string;
  required_fields: string[];
  data: Record<string, any>;
  completion_pct: number;
  status: 'Completed' | 'Details Pending';
}

export interface CompanySetupResponse {
  company_id: number;
  company_name: string;
  company_state: 'pre_launch' | 'launched';
  overall_progress_pct: number;
  simulation_ready: boolean;
  cards: SetupCard[];
}

export interface FormSection {
  id: string;
  number: number;
  title: string;
  icon: string;
  helper: string;
  required_label: string;
  default_open: boolean;
}

export interface FormField {
  key: string;
  label: string;
  section: string;
  type: 'int' | 'float' | 'currency' | 'percent' | 'rating' | 'text' | 'select' | 'date';
  unit: string;
  required: boolean;
  min?: number;
  max?: number;
  default?: string;
  options?: string[];
  helper?: string;
}

export interface FormSchema {
  title: string;
  subtitle: string;
  sections: FormSection[];
  fields: FormField[];
}

export interface BusinessEntry {
  id: number;
  company_id: number;
  team: string;
  business_name: string | null;
  industry: string | null;
  period_type: string;
  period_start: string;
  period_end: string;
  normalisation_factor: number;
  units_sold: number;
  sales_revenue: number;
  fixed_costs: number;
  variable_costs: number;
  current_price: number;
  production_cost_per_unit: number;
  current_demand: number;
  expected_demand: number;
  payload: Record<string, any>;
  calculated: Record<string, number | null>;
  derived: Record<string, number | null>;
  created_at: string;
}

export interface AlertItem {
  id: number;
  company_id: number;
  entry_id: number | null;
  simulation_id: number | null;
  rule_id: string;
  severity: 'WARNING' | 'HIGH' | 'CRITICAL';
  title: string;
  message: string;
  financial_impact: string | null;
  operational_impact: string | null;
  corrective_action: string | null;
  field_link: string | null;
  authority_type: 'government' | 'company' | 'internal';
  priority_score: number;
  status: 'new' | 'read' | 'superseded';
  email_sent_at: string | null;
  email_error: string | null;
  created_at: string;
}

export interface RuleItem {
  rule_id: string;
  name: string;
  type: 'common' | 'sector' | 'legal' | 'government' | 'company';
  category: string;
  authority_text: string;
  authority_type: 'government' | 'company' | 'internal';
  sector_id: string | null;
  required_inputs: string[];
  formula_id: string | null;
  formula_text: string | null;
  direction: 'min' | 'max' | null;
  thr_warning: number | null;
  thr_high: number | null;
  thr_critical: number | null;
  unit: string | null;
  message_template: string | null;
  corrective_action: string | null;
  field_link_key: string | null;
  priority_boost: number;
  is_mandatory: boolean;
  is_active: boolean;
  verification_status: string | null;
  source_url: string | null;
  parse_status: string;
  created_by: string;
  latest_evaluation: {
    status: string;
    severity: string | null;
    actual_value: number | null;
    threshold_hit: number | null;
    message: string | null;
  } | null;
}

export interface SimulationRecord {
  id: number;
  company_id: number;
  entry_id: number | null;
  params: Record<string, any>;
  results: {
    horizon_months: number;
    num_runs: number;
    duration_ms: number;
    expected_revenue: number;
    expected_net_profit: number;
    success_probability: number;
    probability_of_loss: number;
    insolvency_risk: number;
    max_potential_loss: number;
    cash_runway_months: number;
    median_insolvent_month: number | null;
    break_even_units_month: number | null;
    payback_month_median: number | null;
    payback_unreached_pct: number;
    capacity_bottleneck_pct: number;
    percentiles: {
      revenue: { p10: number; p50: number; p90: number };
      net_profit: { p10: number; p50: number; p90: number };
      closing_cash: { p10: number; p50: number; p90: number };
    };
    scenarios: {
      best: { revenue: number; profit: number; closing_cash: number; risk_label: string };
      expected: { revenue: number; profit: number; closing_cash: number; risk_label: string };
      worst: { revenue: number; profit: number; closing_cash: number; risk_label: string };
    };
    forecast_series: Array<{
      month: number;
      label: string;
      worst_revenue: number;
      expected_revenue: number;
      best_revenue: number;
      worst_profit: number;
      expected_profit: number;
      best_profit: number;
    }>;
    sensitivity: Array<{
      factor: string;
      low_profit: number;
      high_profit: number;
      delta_low: number;
      delta_high: number;
      spread: number;
    }>;
    insights: Array<{ type: string; title: string; text: string }>;
    assumptions: Record<string, any>;
    scoring?: {
      viability_score: number;
      overall_risk_pct: number;
      risk_classification: 'Low' | 'Moderate' | 'High';
      weight_label: string;
      category_breakdown: Array<{
        category: string;
        default_weight: number;
        normalised_weight: number;
        rules_evaluated: number;
        category_penalty: number;
        score: number;
      }>;
      risk_indicators: Array<{
        key: string;
        label: string;
        color: 'green' | 'yellow' | 'red';
        status: string;
        detail: string;
      }>;
    };
    disclaimer: string;
  };
  viability: number;
  duration_ms: number;
  created_at: string;
}

export interface AppSettingsData {
  smtp_configured: boolean;
  smtp_host: string | null;
  smtp_port: number;
  alert_email_to: string;
  email_min_severity: 'WARNING' | 'HIGH' | 'CRITICAL';
  default_ai_provider: 'chatgpt' | 'gemini' | 'claude' | 'ideabuddy';
  ideabuddy_url: string;
  last_email_error: string | null;
}
