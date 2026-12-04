import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  IndianRupee,
  Megaphone,
  Package,
  Play,
  Receipt,
  RotateCcw,
  Save,
  Sparkles,
  Tag,
  Users,
} from 'lucide-react';
import { ApiError, apiRequest, formatINR, getStoredApiKey, setStoredApiKey } from '../api/client';
import { FormField, FormSchema } from '../types';

const SECTION_ICONS: Record<string, React.FC<{ className?: string }>> = {
  Building2,
  IndianRupee,
  Users,
  Package,
  Receipt,
  Megaphone,
  Tag,
};

function defaultDates() {
  const end = new Date();
  const start = new Date();
  start.setDate(end.getDate() - 29);
  return {
    period_start: start.toISOString().slice(0, 10),
    period_end: end.toISOString().slice(0, 10),
  };
}

export const EntryFormPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const focusField = searchParams.get('focus') || '';

  const [schema, setSchema] = useState<FormSchema | null>(null);
  const [values, setValues] = useState<Record<string, any>>(() => ({
    team: 'Team A',
    period_type: 'Monthly',
    ...defaultDates(),
  }));
  const [openSections, setOpenSections] = useState<Record<string, boolean>>({});
  const [manualTotals, setManualTotals] = useState<{ fixed: boolean; variable: boolean }>({
    fixed: false,
    variable: false,
  });

  const [attemptedSubmit, setAttemptedSubmit] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [serverErrors, setServerErrors] = useState<Record<string, string>>({});
  const [submitResult, setSubmitResult] = useState<any>(null);
  const [draftMsg, setDraftMsg] = useState('');
  const [masterKey, setMasterKey] = useState(() => getStoredApiKey());

  useEffect(() => {
    apiRequest<FormSchema>('/form-schema').then((sc) => {
      setSchema(sc);
      const initialOpen: Record<string, boolean> = {};
      sc.sections.forEach((s) => {
        initialOpen[s.id] = s.default_open;
      });
      if (focusField) {
        const target = sc.fields.find((f) => f.key === focusField);
        if (target) initialOpen[target.section] = true;
      }
      setOpenSections(initialOpen);
    });
  }, [focusField]);

  useEffect(() => {
    if (focusField && schema) {
      setTimeout(() => {
        const el = document.getElementById(`field-${focusField}`);
        if (el) {
          el.scrollIntoView({ behavior: 'smooth', block: 'center' });
          el.focus();
        }
      }, 150);
    }
  }, [focusField, schema]);

  // Auto-fill fixed_costs & variable_costs from breakdown unless user typed total manually
  const handleFieldChange = (key: string, val: any) => {
    setValues((prev) => {
      const next = { ...prev, [key]: val };
      if (key === 'fixed_costs') {
        setManualTotals((m) => ({ ...m, fixed: val !== '' }));
      } else if (key === 'variable_costs') {
        setManualTotals((m) => ({ ...m, variable: val !== '' }));
      } else if (['salaries', 'rent', 'utilities', 'maintenance', 'other_opex'].includes(key) && !manualTotals.fixed) {
        const sum = ['salaries', 'rent', 'utilities', 'maintenance', 'other_opex'].reduce(
          (acc, k) => acc + (Number(next[k]) || 0),
          0
        );
        if (sum > 0) next.fixed_costs = String(sum);
      } else if (['delivery_expenses', 'packaging_costs'].includes(key) && !manualTotals.variable) {
        const sum = ['delivery_expenses', 'packaging_costs'].reduce(
          (acc, k) => acc + (Number(next[k]) || 0),
          0
        );
        if (sum > 0) next.variable_costs = String(sum);
      }
      return next;
    });
    if (serverErrors[key]) {
      setServerErrors((prev) => {
        const copy = { ...prev };
        delete copy[key];
        return copy;
      });
    }
  };

  // Client validation mirroring Section 6.4
  const validation = useMemo(() => {
    const reqErrors: Record<string, string> = {};
    const optErrors: Record<string, string> = {};
    const warnings: string[] = [];
    if (!schema) return { reqErrors, optErrors, warnings, isValid: false };

    for (const f of schema.fields) {
      const raw = values[f.key];
      const empty = raw === undefined || raw === null || String(raw).trim() === '';
      if (f.required && empty) {
        reqErrors[f.key] = `${f.label} is required`;
        continue;
      }
      if (empty) continue;

      if (['int', 'float', 'currency', 'percent', 'rating'].includes(f.type)) {
        const num = Number(raw);
        if (Number.isNaN(num)) {
          (f.required ? reqErrors : optErrors)[f.key] = 'Must be a number';
          continue;
        }
        if (f.min !== undefined && num < f.min) {
          (f.required ? reqErrors : optErrors)[f.key] = `Must be ≥ ${f.min}`;
        }
        if (f.max !== undefined && num > f.max) {
          (f.required ? reqErrors : optErrors)[f.key] = `Must be ≤ ${f.max}`;
        }
        if (f.type === 'int' && !Number.isInteger(num)) {
          (f.required ? reqErrors : optErrors)[f.key] = 'Must be a whole number';
        }
      }
    }

    // Cross-field rules
    if (values.period_start && values.period_end) {
      if (values.period_end < values.period_start) {
        reqErrors.period_end = 'End date must be on or after start date';
      }
      const today = new Date().toISOString().slice(0, 10);
      if (values.period_end > today) {
        reqErrors.period_end = 'End date cannot be in the future';
      }
    }

    if (values.orders_received !== undefined && values.orders_received !== '') {
      const rec = Number(values.orders_received) || 0;
      const can = Number(values.orders_cancelled) || 0;
      const ret = Number(values.orders_returned) || 0;
      if (can + ret > rec) {
        optErrors.orders_cancelled = 'Cancelled + returned orders cannot exceed orders received';
      }
    }

    if (values.sales_revenue && (values.revenue_online || values.revenue_offline)) {
      const rev = Number(values.sales_revenue) || 0;
      const on = Number(values.revenue_online) || 0;
      const off = Number(values.revenue_offline) || 0;
      if (on + off > rev * 1.01) {
        optErrors.revenue_online = 'Online + offline revenue exceeds total sales revenue';
      }
    }

    // Warnings
    const u = Number(values.units_sold);
    const rev = Number(values.sales_revenue);
    const price = Number(values.current_price);
    if (u > 0 && rev > 0 && price > 0) {
      const asp = rev / u;
      if (Math.abs(asp - price) / price > 0.25) {
        warnings.push(
          `Average selling price (${formatINR(asp, true)}) differs from current price (${formatINR(price, true)}) by >25%.`
        );
      }
    }

    const fixedSum = ['salaries', 'rent', 'utilities', 'maintenance', 'other_opex'].reduce(
      (a, k) => a + (Number(values[k]) || 0),
      0
    );
    if (fixedSum > 0 && values.fixed_costs !== '' && Number(values.fixed_costs) < fixedSum) {
      warnings.push('Manual Fixed Costs is less than the sum of fixed cost breakdown items.');
    }

    const allErrs = { ...reqErrors, ...optErrors };
    return { reqErrors, optErrors, allErrs, warnings, isValid: Object.keys(allErrs).length === 0 };
  }, [schema, values]);

  // Automatic Calculations (Section 6.3)
  const calc = useMemo(() => {
    const units = Number(values.units_sold) || 0;
    const rev = Number(values.sales_revenue) || 0;
    const fixed = Number(values.fixed_costs) || 0;
    const variable = Number(values.variable_costs) || 0;
    const mkt = Number(values.marketing_spend) || 0;
    const price = Number(values.current_price) || 0;
    const prod = Number(values.production_cost_per_unit) || 0;

    const asp = units > 0 && values.sales_revenue !== '' ? rev / units : null;
    const totalExpenses = fixed + variable + mkt;
    const profitPerUnit = price - prod;
    const estProfit = rev - totalExpenses;
    const margin = rev > 0 ? (estProfit / rev) * 100 : null;
    const cogs = units * prod;
    return { asp, totalExpenses, profitPerUnit, estProfit, margin, cogs };
  }, [values]);

  const buildCleanPayload = () => {
    const out: Record<string, any> = {};
    if (!schema) return out;
    for (const f of schema.fields) {
      const raw = values[f.key];
      if (raw === undefined || raw === null || String(raw).trim() === '') {
        out[f.key] = null; // Optional empty fields sent as null, never 0
      } else if (['int', 'float', 'currency', 'percent', 'rating'].includes(f.type)) {
        out[f.key] = Number(raw);
      } else {
        out[f.key] = raw;
      }
    }
    return out;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAttemptedSubmit(true);
    if (!validation.isValid || submitting) return;

    setSubmitting(true);
    setServerErrors({});
    setSubmitResult(null);
    try {
      const res = await apiRequest('/entries?run_simulation=true', {
        method: 'POST',
        body: JSON.stringify(buildCleanPayload()),
      });
      setSubmitResult(res);
    } catch (err: any) {
      if (err instanceof ApiError && err.fields.length > 0) {
        const mapped: Record<string, string> = {};
        err.fields.forEach((f) => {
          mapped[f.field] = f.message;
        });
        setServerErrors(mapped);
      } else {
        setServerErrors({ _form: err.message || 'Submission failed.' });
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setValues({ team: 'Team A', period_type: 'Monthly', ...defaultDates() });
    setManualTotals({ fixed: false, variable: false });
    setAttemptedSubmit(false);
    setServerErrors({});
    setSubmitResult(null);
  };

  const handleSaveDraft = () => {
    sessionStorage.setItem('vm_entry_draft', JSON.stringify(values));
    setDraftMsg('Draft saved in browser memory.');
    setTimeout(() => setDraftMsg(''), 3000);
  };

  const handleLoadDemo = () => {
    const dates = defaultDates();
    setManualTotals({ fixed: true, variable: true });
    setValues({
      team: values.team || 'Team A',
      business_name: 'QuickBite Cloud Kitchen',
      industry: 'Food & Beverage',
      period_type: 'Monthly',
      ...dates,
      units_sold: '1550',
      sales_revenue: '434000',
      orders_received: '1700',
      orders_cancelled: '90',
      orders_returned: '60',
      discount_pct: '15',
      current_demand: '1750',
      expected_demand: '2900',
      new_customers: '210',
      retention_rate_pct: '62',
      complaints: '85',
      satisfaction_score: '6.4',
      raw_material_purchased_qty: '1850',
      purchase_cost: '230000',
      stock_wasted_qty: '180',
      supplier_cost_change_pct: '14',
      fixed_costs: '260000',
      salaries: '155000',
      rent: '75000',
      utilities: '20000',
      maintenance: '10000',
      variable_costs: '100000',
      delivery_expenses: '60000',
      packaging_costs: '40000',
      marketing_spend: '85000',
      current_price: '280',
      production_cost_per_unit: '205',
      competitor_avg_price: '235',
    });
  };

  if (!schema) {
    return <div className="p-8 text-center text-sm text-[#64748B]">Loading entry form schema...</div>;
  }

  const missingReqList = Object.entries(validation.reqErrors || {});

  return (
    <div className="min-h-screen bg-[#F5F8FD] py-8 px-4">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* Header */}
        <div className="vm-card p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#2563EB] text-white flex items-center justify-center font-bold shrink-0">
              VM
            </div>
            <div>
              <h1 className="text-xl font-bold text-[#0F172A]">{schema.title}</h1>
              <p className="text-sm text-[#64748B]">{schema.subtitle}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLoadDemo}
            className="px-4 py-2 rounded-xl border border-[#DBE7F5] bg-[#F5F8FD] text-xs font-semibold text-[#2563EB] hover:bg-blue-50 flex items-center gap-1.5 shrink-0"
          >
            <Sparkles className="w-3.5 h-3.5" /> Fill Demo Data
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {schema.sections.map((sec) => {
            const Icon = SECTION_ICONS[sec.icon] || Building2;
            const secFields = schema.fields.filter((f) => f.section === sec.id);
            const isOpen = !!openSections[sec.id];
            return (
              <div key={sec.id} className="vm-card overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenSections((p) => ({ ...p, [sec.id]: !p[sec.id] }))}
                  className="w-full px-6 py-4 flex items-center justify-between bg-white hover:bg-[#F5F8FD]/70 text-left"
                >
                  <div className="flex items-center gap-3">
                    <span className="w-7 h-7 rounded-full bg-[#2563EB]/10 text-[#2563EB] text-xs font-bold flex items-center justify-center">
                      {sec.number}
                    </span>
                    <Icon className="w-4 h-4 text-[#2563EB]" />
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-[#0F172A]">{sec.title}</span>
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                            sec.required_label === 'Required'
                              ? 'bg-blue-50 text-[#2563EB]'
                              : 'bg-slate-100 text-[#64748B]'
                          }`}
                        >
                          {sec.required_label}
                        </span>
                      </div>
                      <p className="text-xs text-[#64748B]">{sec.helper}</p>
                    </div>
                  </div>
                  {isOpen ? <ChevronUp className="w-4 h-4 text-[#64748B]" /> : <ChevronDown className="w-4 h-4 text-[#64748B]" />}
                </button>

                {isOpen && (
                  <div className="p-6 border-t border-[#DBE7F5] grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 bg-[#F5F8FD]/40">
                    {secFields.map((f) => renderField(f))}
                  </div>
                )}
              </div>
            );
          })}

          {/* Automatic Calculations Read-only Card */}
          <div className="vm-card p-5 space-y-3">
            <h3 className="text-sm font-semibold text-[#0F172A]">Automatic Calculations (Live Read-Only Summary)</h3>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
              <CalcBox label="Avg Selling Price" value={calc.asp !== null ? formatINR(calc.asp, true) : '—'} />
              <CalcBox label="Total Expenses" value={formatINR(calc.totalExpenses)} />
              <CalcBox label="Profit / Unit" value={formatINR(calc.profitPerUnit, true)} />
              <CalcBox label="Estimated Profit" value={formatINR(calc.estProfit)} highlight={calc.estProfit < 0} />
              <CalcBox label="Profit Margin" value={calc.margin !== null ? `${calc.margin.toFixed(1)}%` : '—'} />
              <CalcBox label="Estimated COGS" value={formatINR(calc.cogs)} />
            </div>
          </div>

          {/* Warnings */}
          {validation.warnings.length > 0 && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 space-y-1">
              {validation.warnings.map((w, idx) => (
                <div key={idx} className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          )}

          {/* Missing/Invalid Required Summary */}
          {(attemptedSubmit && missingReqList.length > 0) || serverErrors._form ? (
            <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-xs text-[#DC2626] space-y-1">
              {serverErrors._form && <div className="font-semibold">{serverErrors._form}</div>}
              {missingReqList.length > 0 && (
                <>
                  <div className="font-semibold">Please fix these required fields before running simulation:</div>
                  <ul className="list-disc pl-5">
                    {missingReqList.map(([k, msg]) => (
                      <li key={k}>{msg}</li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          ) : null}

          {/* Action Buttons */}
          <div className="vm-card p-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleReset}
                className="px-4 py-2.5 rounded-xl border border-[#DBE7F5] text-xs font-semibold hover:bg-slate-50 flex items-center gap-1.5"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Reset Form
              </button>
              <button
                type="button"
                onClick={handleSaveDraft}
                className="px-4 py-2.5 rounded-xl border border-[#DBE7F5] text-xs font-semibold hover:bg-slate-50 flex items-center gap-1.5"
              >
                <Save className="w-3.5 h-3.5" /> Save as Draft
              </button>
              {draftMsg && <span className="text-xs text-[#16A34A] self-center">{draftMsg}</span>}
            </div>

            <button
              type="submit"
              disabled={!validation.isValid || submitting}
              className="px-6 py-3 rounded-xl bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2 shadow-sm"
            >
              <Play className="w-4 h-4" />
              {submitting ? 'Preparing your business simulation...' : 'Run Monte Carlo Simulation'}
            </button>
          </div>
        </form>

        {/* Live Result Panel after submission (P1) */}
        {submitResult && (
          <div className="vm-card p-6 border-l-4 border-l-[#16A34A] space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <CheckCircle2 className="w-5 h-5 text-[#16A34A]" />
                <div>
                  <h3 className="text-base font-semibold text-[#0F172A]">
                    Entry #{submitResult.entry_id} Submitted — Live Result ({submitResult.company_name})
                  </h3>
                  <p className="text-xs text-[#64748B]">
                    Alerts and simulation results are now live on the Master Dashboard.
                  </p>
                </div>
              </div>
              <div className="text-right">
                <div className="text-xs text-[#64748B]">Viability Score</div>
                <div className="text-2xl font-bold text-[#2563EB]">{submitResult.viability} / 100</div>
              </div>
            </div>

            {submitResult.alerts && submitResult.alerts.length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-semibold text-[#0F172A]">Top 3 Triggered Alerts:</div>
                {submitResult.alerts.slice(0, 3).map((al: any) => (
                  <div key={al.id} className="p-3 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5] text-xs">
                    <span className="font-bold mr-2">[{al.severity}]</span>
                    <span className="font-semibold">{al.title}:</span> {al.message}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Footer: Connect to master API key */}
        <div className="text-xs text-[#64748B] flex flex-wrap items-center justify-between gap-2 px-2">
          <span>VentureMind AI · Standalone Entry Endpoint (/entry)</span>
          <div className="flex items-center gap-2">
            <label>Master API Key:</label>
            <input
              type="password"
              value={masterKey}
              onChange={(e) => {
                setMasterKey(e.target.value);
                setStoredApiKey(e.target.value);
              }}
              placeholder="Auto-configured"
              className="px-2.5 py-1 rounded-lg border border-[#DBE7F5] bg-white text-xs w-44"
            />
          </div>
        </div>
      </div>
    </div>
  );

  function renderField(f: FormField) {
    const val = values[f.key] ?? '';
    const fieldErr =
      serverErrors[f.key] ||
      (f.required ? (attemptedSubmit || val !== '' ? validation.reqErrors[f.key] : undefined) : validation.optErrors[f.key]);
    const isHighlighted = Boolean(fieldErr) || focusField === f.key;

    return (
      <div key={f.key} className="space-y-1">
        <label htmlFor={`field-${f.key}`} className="block text-xs font-medium text-[#0F172A]">
          {f.label}
          {f.required ? (
            <span className="text-[#DC2626] ml-0.5">*</span>
          ) : (
            <span className="text-[#64748B] font-normal ml-1">(optional)</span>
          )}
          {f.unit && <span className="text-[#64748B] font-normal ml-1">[{f.unit}]</span>}
        </label>

        {f.type === 'select' ? (
          <select
            id={`field-${f.key}`}
            value={val}
            onChange={(e) => handleFieldChange(f.key, e.target.value)}
            className={`w-full px-3 py-2 rounded-xl border text-sm bg-white outline-none ${
              isHighlighted ? 'border-[#DC2626] ring-1 ring-red-200' : 'border-[#DBE7F5] focus:border-[#2563EB]'
            }`}
          >
            {!f.required && <option value="">Select...</option>}
            {(f.options || []).map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        ) : (
          <input
            id={`field-${f.key}`}
            type={f.type === 'date' ? 'date' : f.type === 'text' ? 'text' : 'number'}
            step={f.type === 'int' ? '1' : 'any'}
            min={f.min}
            max={f.max}
            value={val}
            onChange={(e) => handleFieldChange(f.key, e.target.value)}
            className={`w-full px-3 py-2 rounded-xl border text-sm bg-white outline-none ${
              isHighlighted ? 'border-[#DC2626] ring-1 ring-red-200' : 'border-[#DBE7F5] focus:border-[#2563EB]'
            }`}
          />
        )}

        {fieldErr && <div className="text-[11px] text-[#DC2626]">{fieldErr}</div>}
        {!fieldErr && f.helper && <div className="text-[11px] text-[#64748B]">{f.helper}</div>}
      </div>
    );
  }
};

const CalcBox: React.FC<{ label: string; value: string; highlight?: boolean }> = ({ label, value, highlight }) => (
  <div className="p-3 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5]">
    <div className="text-[11px] text-[#64748B]">{label}</div>
    <div className={`text-sm font-bold mt-0.5 ${highlight ? 'text-[#DC2626]' : 'text-[#0F172A]'}`}>{value}</div>
  </div>
);
