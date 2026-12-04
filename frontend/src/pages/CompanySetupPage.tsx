import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Boxes,
  Building2,
  CheckCircle2,
  Clock,
  Cog,
  IndianRupee,
  Play,
  Plus,
  SearchCheck,
  Trash2,
  Users,
  X,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { Company, CompanySetupResponse, SetupCard } from '../types';

interface CompanySetupPageProps {
  company: Company | null;
  onUpdated: () => void;
}

const CARD_ICONS: Record<string, React.FC<{ className?: string }>> = {
  company_details: Building2,
  financial_details: IndianRupee,
  market_research: SearchCheck,
  operations: Cog,
  inventory: Boxes,
  team_attendance: Users,
};

const INDUSTRIES = ['Food & Beverage', 'Retail', 'Manufacturing', 'E-commerce', 'Services', 'Other'];

export const CompanySetupPage: React.FC<CompanySetupPageProps> = ({ company, onUpdated }) => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [setup, setSetup] = useState<CompanySetupResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [activeCard, setActiveCard] = useState<SetupCard | null>(null);
  const [formData, setFormData] = useState<Record<string, any>>({});
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const loadSetup = async () => {
    if (!company) return;
    setLoading(true);
    try {
      const res = await apiRequest<CompanySetupResponse>(`/companies/${company.id}/setup`);
      setSetup(res);
      const cardParam = searchParams.get('card');
      if (cardParam) {
        const found = res.cards.find((c) => c.card_key === cardParam);
        if (found) {
          openCard(found);
        }
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSetup();
  }, [company?.id]);

  const openCard = (card: SetupCard) => {
    setActiveCard(card);
    const cloned = JSON.parse(JSON.stringify(card.data || {}));
    if (card.card_key === 'market_research' && (!Array.isArray(cloned.competitors) || cloned.competitors.length === 0)) {
      cloned.competitors = [{ name: '', avg_price: '' }];
    }
    setFormData(cloned);
    setErrorMsg('');
  };

  const isCardFormValid = (card: SetupCard, data: Record<string, any>): boolean => {
    for (const req of card.required_fields) {
      const val = data[req];
      if (req === 'competitors') {
        if (
          !Array.isArray(val) ||
          !val.some((c: any) => c && String(c.name || '').trim() !== '' && c.avg_price !== '' && c.avg_price !== null && Number(c.avg_price) >= 0)
        ) {
          return false;
        }
      } else if (val === undefined || val === null || String(val).trim() === '') {
        return false;
      }
    }
    return true;
  };

  const handleSaveCard = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!company || !activeCard) return;
    setSaving(true);
    setErrorMsg('');
    try {
      const cleaned = { ...formData };
      if (activeCard.card_key === 'market_research' && Array.isArray(cleaned.competitors)) {
        cleaned.competitors = cleaned.competitors
          .filter((c: any) => c && String(c.name || '').trim() !== '')
          .map((c: any) => ({ name: String(c.name).trim(), avg_price: Number(c.avg_price) }));
      }
      const res = await apiRequest<CompanySetupResponse>(`/companies/${company.id}/setup`, {
        method: 'PUT',
        body: JSON.stringify({ card_key: activeCard.card_key, data: cleaned }),
      });
      setSetup(res);
      setActiveCard(null);
      onUpdated();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to save details.');
    } finally {
      setSaving(false);
    }
  };

  if (!company) {
    return (
      <div className="vm-card p-8 text-center text-sm text-[#64748B]">
        Select or create a company from the top dropdown to configure setup cards.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="vm-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Company Setup — {company.name}</h1>
          <p className="text-sm text-[#64748B]">
            Complete Company Details and Financial Details (100%) to unlock the full Monte Carlo simulation.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-xs text-[#64748B]">Overall Progress</div>
            <div className="text-lg font-bold text-[#2563EB]">{setup?.overall_progress_pct ?? 0}%</div>
          </div>
          <button
            type="button"
            disabled={!setup?.simulation_ready}
            onClick={() => navigate('/simulation')}
            className="px-4 py-2.5 rounded-xl bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
          >
            <Play className="w-4 h-4" />
            Run Simulation
          </button>
        </div>
      </div>

      {loading && !setup ? (
        <div className="vm-card p-8 text-center text-sm text-[#64748B]">Loading company setup...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {(setup?.cards || []).map((card) => {
            const Icon = CARD_ICONS[card.card_key] || Building2;
            const completed = card.completion_pct >= 100;
            return (
              <div key={card.card_key} className="vm-card p-5 flex flex-col justify-between gap-4">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-[#2563EB]/10 text-[#2563EB] flex items-center justify-center shrink-0">
                        <Icon className="w-5 h-5" />
                      </div>
                      <div>
                        <h3 className="text-base font-semibold text-[#0F172A]">{card.title}</h3>
                        <p className="text-xs text-[#64748B]">{card.description}</p>
                      </div>
                    </div>
                    <span
                      className={`px-2.5 py-1 rounded-full text-[11px] font-semibold flex items-center gap-1 shrink-0 ${
                        completed ? 'bg-green-50 text-[#16A34A]' : 'bg-amber-50 text-amber-700'
                      }`}
                    >
                      {completed ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Clock className="w-3.5 h-3.5" />}
                      {card.status}
                    </span>
                  </div>

                  <div className="mt-4">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-[#64748B]">Completion</span>
                      <span className="font-semibold text-[#0F172A]">{card.completion_pct}%</span>
                    </div>
                    <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${
                          completed ? 'bg-[#16A34A]' : 'bg-[#2563EB]'
                        }`}
                        style={{ width: `${card.completion_pct}%` }}
                      />
                    </div>
                  </div>
                </div>

                {/* Bottom level indicator + Edit/Open button */}
                <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-1.5">
                    {[25, 50, 75, 100].map((step) => (
                      <span
                        key={step}
                        className={`w-5 h-1.5 rounded-full ${
                          card.completion_pct >= step ? 'bg-[#16A34A]' : 'bg-slate-200'
                        }`}
                      />
                    ))}
                    <span className="text-[11px] text-[#64748B] ml-1">Level</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => openCard(card)}
                    className="px-3.5 py-1.5 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5] text-xs font-semibold text-[#2563EB] hover:bg-[#2563EB] hover:text-white transition-colors"
                  >
                    Edit / Open Card
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Large Overlay Panel */}
      {activeCard && (
        <div className="fixed inset-0 !mt-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl border border-[#DBE7F5] shadow-2xl max-w-2xl w-full max-h-[90vh] flex flex-col overflow-hidden">
            <div className="px-6 py-4 border-b border-[#DBE7F5] flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-[#0F172A]">{activeCard.title}</h2>
                <p className="text-xs text-[#64748B]">{activeCard.description}</p>
              </div>
              <button
                type="button"
                onClick={() => setActiveCard(null)}
                className="p-1.5 text-[#64748B] hover:text-[#0F172A]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveCard} className="p-6 overflow-y-auto space-y-4">
              {activeCard.card_key === 'company_details' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <FieldInput label="Company Name" required value={formData.name} onChange={(v) => setFormData({ ...formData, name: v })} />
                  <FieldSelect label="Industry" required options={INDUSTRIES} value={formData.industry} onChange={(v) => setFormData({ ...formData, industry: v })} />
                  <FieldInput label="Location (City, State)" required value={formData.location} onChange={(v) => setFormData({ ...formData, location: v })} placeholder="e.g. Bengaluru, Karnataka" />
                  <FieldSelect label="Business Model" required options={['B2C', 'B2B', 'Both']} value={formData.business_model} onChange={(v) => setFormData({ ...formData, business_model: v })} />
                  <FieldSelect
                    label="Company State"
                    required
                    options={[
                      { value: 'pre_launch', label: 'Pre-launch' },
                      { value: 'launched', label: 'Launched' },
                    ]}
                    value={formData.company_state}
                    onChange={(v) => setFormData({ ...formData, company_state: v })}
                  />
                  <FieldInput label="Target Customers" value={formData.target_customers} onChange={(v) => setFormData({ ...formData, target_customers: v })} />
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-medium mb-1">Product Description</label>
                    <textarea
                      rows={3}
                      value={formData.product_description || ''}
                      onChange={(e) => setFormData({ ...formData, product_description: e.target.value })}
                      className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm outline-none focus:border-[#2563EB]"
                    />
                  </div>
                </div>
              )}

              {activeCard.card_key === 'financial_details' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <FieldInput label="Initial Capital (₹)" type="number" required value={formData.initial_capital} onChange={(v) => setFormData({ ...formData, initial_capital: v === '' ? '' : Number(v) })} />
                  <FieldInput label="External Funding (₹)" type="number" value={formData.funding} onChange={(v) => setFormData({ ...formData, funding: v === '' ? '' : Number(v) })} />
                  <FieldInput label="One-time Startup Cost (₹)" type="number" required value={formData.startup_cost} onChange={(v) => setFormData({ ...formData, startup_cost: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Monthly Marketing Budget (₹)" type="number" required value={formData.marketing_budget} onChange={(v) => setFormData({ ...formData, marketing_budget: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Monthly Operating Expenses (₹)" type="number" required value={formData.monthly_expenses} onChange={(v) => setFormData({ ...formData, monthly_expenses: v === '' ? '' : Number(v) })} />
                </div>
              )}

              {activeCard.card_key === 'market_research' && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <FieldInput label="Target Customers" required value={formData.target_customers} onChange={(v) => setFormData({ ...formData, target_customers: v })} />
                    <FieldInput label="Average Order Value (₹)" type="number" required value={formData.average_order_value} onChange={(v) => setFormData({ ...formData, average_order_value: v === '' ? '' : Number(v) })} />
                    <div className="sm:col-span-2">
                      <FieldInput label="Target Market / Geography" value={formData.target_market} onChange={(v) => setFormData({ ...formData, target_market: v })} />
                    </div>
                  </div>
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <label className="text-xs font-medium">
                        Competitors (at least 1) <span className="text-[#DC2626]">*</span>
                      </label>
                      <button
                        type="button"
                        onClick={() =>
                          setFormData({
                            ...formData,
                            competitors: [...(formData.competitors || []), { name: '', avg_price: '' }],
                          })
                        }
                        className="text-xs text-[#2563EB] font-medium flex items-center gap-1"
                      >
                        <Plus className="w-3.5 h-3.5" /> Add Competitor
                      </button>
                    </div>
                    <div className="space-y-2">
                      {(formData.competitors || []).map((c: any, idx: number) => (
                        <div key={idx} className="flex gap-2 items-center">
                          <input
                            type="text"
                            placeholder="Competitor name"
                            value={c.name || ''}
                            onChange={(e) => {
                              const next = [...formData.competitors];
                              next[idx] = { ...next[idx], name: e.target.value };
                              setFormData({ ...formData, competitors: next });
                            }}
                            className="flex-1 px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm"
                          />
                          <input
                            type="number"
                            placeholder="Avg price (₹)"
                            value={c.avg_price ?? ''}
                            onChange={(e) => {
                              const next = [...formData.competitors];
                              next[idx] = { ...next[idx], avg_price: e.target.value };
                              setFormData({ ...formData, competitors: next });
                            }}
                            className="w-36 px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm"
                          />
                          {(formData.competitors || []).length > 1 && (
                            <button
                              type="button"
                              onClick={() => {
                                const next = formData.competitors.filter((_: any, i: number) => i !== idx);
                                setFormData({ ...formData, competitors: next });
                              }}
                              className="p-2 text-[#DC2626] hover:bg-red-50 rounded-lg"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {activeCard.card_key === 'operations' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <FieldInput label="Daily Orders" type="number" required value={formData.daily_orders} onChange={(v) => setFormData({ ...formData, daily_orders: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Monthly Production Capacity (units/month)" type="number" required value={formData.production_capacity} onChange={(v) => setFormData({ ...formData, production_capacity: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Primary Suppliers" value={formData.suppliers} onChange={(v) => setFormData({ ...formData, suppliers: v })} />
                  <FieldInput label="Delivery Capacity" value={formData.delivery_capacity} onChange={(v) => setFormData({ ...formData, delivery_capacity: v })} />
                </div>
              )}

              {activeCard.card_key === 'inventory' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <FieldInput label="Primary Product Name" required value={formData.product_name} onChange={(v) => setFormData({ ...formData, product_name: v })} />
                  <FieldInput label="Available Stock (units)" type="number" required value={formData.available_stock} onChange={(v) => setFormData({ ...formData, available_stock: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Reorder Level (units)" type="number" required value={formData.reorder_level} onChange={(v) => setFormData({ ...formData, reorder_level: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Unit Cost (₹)" type="number" required value={formData.unit_cost} onChange={(v) => setFormData({ ...formData, unit_cost: v === '' ? '' : Number(v) })} />
                </div>
              )}

              {activeCard.card_key === 'team_attendance' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <FieldInput label="Total Employees" type="number" required value={formData.total_employees} onChange={(v) => setFormData({ ...formData, total_employees: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Required Employees" type="number" required value={formData.required_employees} onChange={(v) => setFormData({ ...formData, required_employees: v === '' ? '' : Number(v) })} />
                  <FieldInput label="Shifts" value={formData.shifts} onChange={(v) => setFormData({ ...formData, shifts: v })} />
                  <FieldInput label="Attendance (%)" type="number" value={formData.attendance_pct} onChange={(v) => setFormData({ ...formData, attendance_pct: v === '' ? '' : Number(v) })} />
                </div>
              )}

              {errorMsg && <div className="text-xs text-[#DC2626]">{errorMsg}</div>}

              <div className="pt-3 border-t border-[#DBE7F5] flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setActiveCard(null)}
                  className="px-4 py-2 rounded-xl border border-[#DBE7F5] text-sm font-medium"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={!isCardFormValid(activeCard, formData) || saving}
                  className="px-5 py-2 rounded-xl bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  {saving ? 'Saving...' : 'Save Details'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

const FieldInput: React.FC<{
  label: string;
  value: any;
  onChange: (v: string) => void;
  type?: string;
  required?: boolean;
  placeholder?: string;
}> = ({ label, value, onChange, type = 'text', required = false, placeholder }) => (
  <div>
    <label className="block text-xs font-medium mb-1">
      {label} {required && <span className="text-[#DC2626]">*</span>}
    </label>
    <input
      type={type}
      min={type === 'number' ? 0 : undefined}
      step="any"
      value={value ?? ''}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm outline-none focus:border-[#2563EB]"
    />
  </div>
);

const FieldSelect: React.FC<{
  label: string;
  value: any;
  onChange: (v: string) => void;
  options: Array<string | { value: string; label: string }>;
  required?: boolean;
}> = ({ label, value, onChange, options, required = false }) => (
  <div>
    <label className="block text-xs font-medium mb-1">
      {label} {required && <span className="text-[#DC2626]">*</span>}
    </label>
    <select
      value={value ?? ''}
      onChange={(e) => onChange(e.target.value)}
      className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm bg-white outline-none focus:border-[#2563EB]"
    >
      <option value="">Select...</option>
      {options.map((opt) => {
        const val = typeof opt === 'string' ? opt : opt.value;
        const lbl = typeof opt === 'string' ? opt : opt.label;
        return (
          <option key={val} value={val}>
            {lbl}
          </option>
        );
      })}
    </select>
  </div>
);
