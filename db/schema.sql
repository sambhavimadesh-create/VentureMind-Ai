-- VentureMind AI - MySQL 8 Database Schema
-- Engine: InnoDB, Charset: utf8mb4

CREATE DATABASE IF NOT EXISTS venturemind
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE venturemind;

CREATE TABLE IF NOT EXISTS companies (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  team_code VARCHAR(32) NULL,
  industry VARCHAR(120) NULL,
  sector_id VARCHAR(16) NULL,
  location VARCHAR(255) NULL,
  company_state ENUM('pre_launch', 'launched') NOT NULL DEFAULT 'pre_launch',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_companies_team_code (team_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS company_setup (
  id INT AUTO_INCREMENT PRIMARY KEY,
  company_id INT NOT NULL,
  card_key VARCHAR(64) NOT NULL,
  data JSON NOT NULL,
  completion_pct FLOAT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_company_card (company_id, card_key),
  CONSTRAINT fk_setup_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS business_entries (
  id INT AUTO_INCREMENT PRIMARY KEY,
  company_id INT NOT NULL,
  team VARCHAR(32) NOT NULL,
  business_name VARCHAR(255) NULL,
  industry VARCHAR(120) NULL,
  period_type VARCHAR(32) NOT NULL DEFAULT 'Monthly',
  period_start DATE NOT NULL,
  period_end DATE NOT NULL,
  normalisation_factor FLOAT NOT NULL DEFAULT 1.0,
  units_sold INT NOT NULL,
  sales_revenue DOUBLE NOT NULL,
  fixed_costs DOUBLE NOT NULL,
  variable_costs DOUBLE NOT NULL,
  current_price DOUBLE NOT NULL,
  production_cost_per_unit DOUBLE NOT NULL,
  current_demand INT NOT NULL,
  expected_demand INT NOT NULL,
  payload JSON NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_entries_company_created (company_id, created_at),
  CONSTRAINT fk_entries_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS derived_metrics (
  id INT AUTO_INCREMENT PRIMARY KEY,
  entry_id INT NOT NULL,
  metrics JSON NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_derived_entry (entry_id),
  CONSTRAINT fk_derived_entry FOREIGN KEY (entry_id) REFERENCES business_entries(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS sectors (
  sector_id VARCHAR(16) PRIMARY KEY,
  gst_group_id VARCHAR(16) NULL,
  name VARCHAR(255) NOT NULL,
  examples TEXT NULL,
  business_model TEXT NULL,
  considerations TEXT NULL,
  model_type VARCHAR(64) NULL,
  worksheet_name VARCHAR(128) NULL,
  profile_data JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rules (
  rule_id VARCHAR(64) PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  type VARCHAR(32) NOT NULL,
  category VARCHAR(128) NOT NULL,
  authority_text VARCHAR(255) NOT NULL,
  authority_type VARCHAR(32) NOT NULL,
  sector_id VARCHAR(16) NULL,
  applies_to VARCHAR(64) NULL,
  required_inputs JSON NULL,
  formula_id VARCHAR(64) NULL,
  formula_text TEXT NULL,
  direction VARCHAR(16) NULL,
  thr_warning DOUBLE NULL,
  thr_high DOUBLE NULL,
  thr_critical DOUBLE NULL,
  unit VARCHAR(128) NULL,
  message_template TEXT NULL,
  corrective_action TEXT NULL,
  financial_impact TEXT NULL,
  operational_impact TEXT NULL,
  field_link_key VARCHAR(64) NULL,
  priority_boost INT NOT NULL DEFAULT 0,
  is_mandatory BOOLEAN NOT NULL DEFAULT TRUE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  verification_status VARCHAR(255) NULL,
  source_url TEXT NULL,
  effective_date VARCHAR(64) NULL,
  version VARCHAR(32) NULL,
  parse_status VARCHAR(32) NOT NULL DEFAULT 'parsed',
  created_by VARCHAR(64) NOT NULL DEFAULT 'rulebook',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_rules_type_cat (type, category),
  INDEX idx_rules_sector (sector_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notification_templates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  rule_id VARCHAR(64) NOT NULL,
  severity VARCHAR(32) NOT NULL,
  title VARCHAR(255) NOT NULL,
  message TEXT NOT NULL,
  financial_impact TEXT NULL,
  operational_impact TEXT NULL,
  corrective_action TEXT NULL,
  display_conditions TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_notif_rule_sev (rule_id, severity),
  INDEX idx_notif_rule (rule_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS formulas (
  formula_id VARCHAR(64) PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  expression TEXT NOT NULL,
  variables_def TEXT NULL,
  applicable_sector VARCHAR(128) NULL,
  unit VARCHAR(64) NULL,
  notes TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS mc_variables (
  variable_id VARCHAR(64) PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  description TEXT NULL,
  applicable_sector VARCHAR(128) NULL,
  variable_type VARCHAR(64) NULL,
  input_source TEXT NULL,
  unit VARCHAR(64) NULL,
  fixed_or_uncertain VARCHAR(32) NULL,
  distribution VARCHAR(64) NULL,
  parameters TEXT NULL,
  min_value VARCHAR(64) NULL,
  max_value VARCHAR(64) NULL,
  correlation TEXT NULL,
  related_rule_ids TEXT NULL,
  notes TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rule_assumptions (
  assumption_id VARCHAR(64) PRIMARY KEY,
  rule_id VARCHAR(64) NOT NULL,
  assumption_name VARCHAR(255) NULL,
  default_value_text VARCHAR(255) NULL,
  default_thr_warning DOUBLE NULL,
  default_thr_high DOUBLE NULL,
  default_thr_critical DOUBLE NULL,
  unit VARCHAR(128) NULL,
  reason TEXT NULL,
  source TEXT NULL,
  configurable BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_assump_rule (rule_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rule_evaluations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  entry_id INT NOT NULL,
  company_id INT NOT NULL,
  rule_id VARCHAR(64) NOT NULL,
  status VARCHAR(32) NOT NULL,
  severity VARCHAR(32) NULL,
  actual_value DOUBLE NULL,
  threshold_hit DOUBLE NULL,
  message TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_eval_entry (entry_id),
  INDEX idx_eval_company_rule (company_id, rule_id),
  CONSTRAINT fk_eval_entry FOREIGN KEY (entry_id) REFERENCES business_entries(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS simulation_runs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  company_id INT NOT NULL,
  entry_id INT NULL,
  params JSON NOT NULL,
  results JSON NOT NULL,
  viability FLOAT NOT NULL DEFAULT 0,
  duration_ms INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_sim_company_created (company_id, created_at),
  CONSTRAINT fk_sim_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  company_id INT NOT NULL,
  entry_id INT NULL,
  simulation_id INT NULL,
  rule_id VARCHAR(64) NOT NULL,
  severity VARCHAR(32) NOT NULL,
  title VARCHAR(255) NOT NULL,
  message TEXT NOT NULL,
  financial_impact TEXT NULL,
  operational_impact TEXT NULL,
  corrective_action TEXT NULL,
  field_link VARCHAR(255) NULL,
  authority_type VARCHAR(32) NOT NULL,
  priority_score INT NOT NULL DEFAULT 0,
  status VARCHAR(32) NOT NULL DEFAULT 'new',
  email_sent_at TIMESTAMP NULL,
  email_error TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_alerts_company_status_created (company_id, status, created_at),
  CONSTRAINT fk_alerts_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS app_settings (
  setting_key VARCHAR(128) PRIMARY KEY,
  setting_value TEXT NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS audit_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  actor VARCHAR(128) NOT NULL DEFAULT 'system',
  action VARCHAR(128) NOT NULL,
  entity_type VARCHAR(64) NOT NULL,
  entity_id VARCHAR(64) NULL,
  details JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_audit_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
