import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  ExternalLink,
  Lock,
  Mail,
  Plus,
  RotateCcw,
  Search,
  Send,
  Sparkles,
  Trash2,
  Users,
  X,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { AppSettingsData, Company, RuleItem } from '../types';

interface SettingsRuleBookPageProps {
  company: Company | null;
}

export const SettingsRuleBookPage: React.FC<SettingsRuleBookPageProps> = ({ company }) => {
  const [tab, setTab] = useState<'rulebook' | 'notifications' | 'ai' | 'employees'>('rulebook');
  const [rules, setRules] = useState<RuleItem[]>([]);
  const [coverage, setCoverage] = useState<any>(null);
  const [metrics, setMetrics] = useState<Array<{ key: string; label: string; unit: string }>>([]);

  const [q, setQ] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [authFilter, setAuthFilter] = useState('');

  // Add Rule Modal
  const [showAdd, setShowAdd] = useState(false);
  const [newRule, setNewRule] = useState({
    name: '',
    type: 'government' as 'government' | 'company',
    category: 'Financial Management',
    input_metric: 'net_margin_pct',
    direction: 'min' as 'min' | 'max',
    thr_warning: '10',
    thr_high: '5',
    thr_critical: '0',
    message_template: '[{severity}] Custom rule breached: actual {actual} vs threshold {threshold}.',
    corrective_action: 'Review operational costs and pricing.',
    priority_boost: 1,
  });
  const [ruleErr, setRuleErr] = useState('');

  // Edit Threshold Modal
  const [editingRule, setEditingRule] = useState<RuleItem | null>(null);
  const [editThresholds, setEditThresholds] = useState({ w: '', h: '', c: '', boost: 0 });

  // Settings
  const [appSettings, setAppSettings] = useState<AppSettingsData | null>(null);
  const [settingsMsg, setSettingsMsg] = useState('');
  const [testEmailStatus, setTestEmailStatus] = useState('');

  const loadRules = async () => {
    const params = new URLSearchParams();
    if (typeFilter) params.set('type', typeFilter);
    if (authFilter) params.set('authority', authFilter);
    if (q.trim()) params.set('q', q.trim());
    if (company) params.set('company_id', String(company.id));

    const [rList, cov, met] = await Promise.all([
      apiRequest<RuleItem[]>(`/rules?${params.toString()}`),
      apiRequest<any>(`/rules/coverage${company ? `?company_id=${company.id}` : ''}`),
      apiRequest<Array<{ key: string; label: string; unit: string }>>('/rules/metrics'),
    ]);
    setRules(rList);
    setCoverage(cov);
    setMetrics(met);
  };

  const loadSettings = async () => {
    const s = await apiRequest<AppSettingsData>('/settings');
    setAppSettings(s);
  };

  useEffect(() => {
    loadRules();
  }, [typeFilter, authFilter, company?.id]);

  useEffect(() => {
    loadSettings();
  }, []);

  const handleAddRule = async (e: React.FormEvent) => {
    e.preventDefault();
    setRuleErr('');
    try {
      await apiRequest('/rules', {
        method: 'POST',
        body: JSON.stringify({
          ...newRule,
          thr_warning: Number(newRule.thr_warning),
          thr_high: Number(newRule.thr_high),
          thr_critical: Number(newRule.thr_critical),
        }),
      });
      setShowAdd(false);
      setNewRule({ ...newRule, name: '' });
      loadRules();
    } catch (err: any) {
      setRuleErr(err.message || 'Could not add rule.');
    }
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingRule) return;
    setRuleErr('');
    try {
      await apiRequest(`/rules/${editingRule.rule_id}`, {
        method: 'PUT',
        body: JSON.stringify({
          thr_warning: Number(editThresholds.w),
          thr_high: Number(editThresholds.h),
          thr_critical: Number(editThresholds.c),
          priority_boost: Number(editThresholds.boost),
        }),
      });
      setEditingRule(null);
      loadRules();
    } catch (err: any) {
      setRuleErr(err.message || 'Could not update rule.');
    }
  };

  const handleResetRule = async (ruleId: string) => {
    await apiRequest(`/rules/${ruleId}/reset`, { method: 'POST' });
    loadRules();
  };

  const handleDeleteRule = async (ruleId: string) => {
    await apiRequest(`/rules/${ruleId}`, { method: 'DELETE' });
    loadRules();
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!appSettings) return;
    setSettingsMsg('');
    const updated = await apiRequest<AppSettingsData>('/settings', {
      method: 'PUT',
      body: JSON.stringify({
        alert_email_to: appSettings.alert_email_to,
        email_min_severity: appSettings.email_min_severity,
        default_ai_provider: appSettings.default_ai_provider,
        ideabuddy_url: appSettings.ideabuddy_url,
      }),
    });
    setAppSettings(updated);
    setSettingsMsg('Settings saved.');
  };

  const handleSendTestEmail = async () => {
    setTestEmailStatus('Sending...');
    try {
      const res = await apiRequest<{ sent: boolean; to: string }>('/settings/test-email', {
        method: 'POST',
      });
      setTestEmailStatus(`Test email sent to ${res.to}`);
    } catch (err: any) {
      setTestEmailStatus(err.message || 'Email failed.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="vm-card p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Settings & Business Rule Book</h1>
          <p className="text-sm text-[#64748B]">
            Mandatory rule book rules are locked and cannot be deleted. Add custom Government or Company rules anytime.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {[
            { id: 'rulebook', label: 'Rule Book', icon: BookOpen },
            { id: 'notifications', label: 'Notifications', icon: Mail },
            { id: 'ai', label: 'AI & Links', icon: Sparkles },
            { id: 'employees', label: 'Employees & Permissions', icon: Users, disabled: true },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                type="button"
                disabled={t.disabled}
                onClick={() => !t.disabled && setTab(t.id as any)}
                className={`px-3.5 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                  t.disabled
                    ? 'bg-slate-100 text-slate-400 cursor-not-allowed'
                    : tab === t.id
                    ? 'bg-[#2563EB] text-white'
                    : 'bg-[#F5F8FD] text-[#0F172A] hover:bg-slate-200/60'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {t.label}
                {t.disabled && <span className="text-[10px] opacity-75">(Coming soon)</span>}
              </button>
            );
          })}
        </div>
      </div>

      {tab === 'rulebook' && (
        <div className="space-y-4">
          {/* Advisory Banner */}
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0" />
            <span>
              Legal and GST information is for awareness only and may need verification by a compliance professional.
            </span>
          </div>

          {/* Coverage Stats */}
          {coverage && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <StatBox label="Total Rules in DB" value={coverage.total_rules} />
              <StatBox label="Evaluable Implemented" value={coverage.implemented_evaluable} color="text-[#16A34A]" />
              <StatBox label="Advisory Legal / GST" value={coverage.advisory_legal} color="text-[#2563EB]" />
              <StatBox label="Insufficient / Pending" value={coverage.insufficient_unmapped + coverage.formula_pending} color="text-[#64748B]" />
            </div>
          )}

          {/* Search, Filters, Add Rule */}
          <div className="vm-card p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5 flex-1">
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl border border-[#DBE7F5] bg-[#F5F8FD] min-w-[220px]">
                <Search className="w-3.5 h-3.5 text-[#64748B]" />
                <input
                  type="text"
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && loadRules()}
                  placeholder="Search rule ID or name..."
                  className="bg-transparent text-xs outline-none w-full"
                />
              </div>
              <select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs bg-white"
              >
                <option value="">All Types</option>
                <option value="common">Common</option>
                <option value="sector">Sector-Specific</option>
                <option value="legal">Legal / GST (Advisory)</option>
                <option value="government">User Government</option>
                <option value="company">User Company</option>
              </select>
              <select
                value={authFilter}
                onChange={(e) => setAuthFilter(e.target.value)}
                className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs bg-white"
              >
                <option value="">All Authorities</option>
                <option value="government">Government</option>
                <option value="company">Company</option>
                <option value="internal">Internal Assumption</option>
              </select>
              <button
                type="button"
                onClick={loadRules}
                className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs font-medium hover:bg-[#F5F8FD]"
              >
                Search
              </button>
            </div>

            <button
              type="button"
              onClick={() => {
                setRuleErr('');
                setShowAdd(true);
              }}
              className="px-4 py-2 rounded-xl bg-[#2563EB] text-white text-xs font-semibold hover:bg-blue-700 flex items-center gap-1.5"
            >
              <Plus className="w-4 h-4" /> Add Rule
            </button>
          </div>

          {/* Rules Table */}
          <div className="vm-card overflow-hidden">
            <div className="overflow-x-auto w-full">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-[#F5F8FD] border-b border-[#DBE7F5] text-[#64748B]">
                  <th className="py-3 px-4 font-semibold">Rule</th>
                  <th className="py-3 px-4 font-semibold">Type / Authority</th>
                  <th className="py-3 px-4 font-semibold">Thresholds (W / H / C)</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rules.map((r) => (
                  <tr key={r.rule_id} className="hover:bg-[#F5F8FD]/60">
                    <td className="py-3 px-4 max-w-sm">
                      <div className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        {r.is_mandatory && (
                          <span title="Mandatory rule — cannot be deleted or deactivated">
                            <Lock className="w-3.5 h-3.5 text-[#64748B] shrink-0" />
                          </span>
                        )}
                        <span className="font-mono text-[11px] text-[#2563EB]">{r.rule_id}</span>
                        <span>· {r.name}</span>
                      </div>
                      <div className="text-[11px] text-[#64748B] mt-0.5">{r.category}</div>
                      {r.type === 'legal' && (
                        <div className="text-[11px] text-slate-500 mt-1 flex flex-wrap items-center gap-2">
                          <span>Verification: {r.verification_status || 'Requires Verification'}</span>
                          {r.source_url && (
                            <a
                              href={r.source_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-[#2563EB] inline-flex items-center gap-0.5 hover:underline"
                            >
                              Source <ExternalLink className="w-3 h-3" />
                            </a>
                          )}
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <div className="capitalize font-medium">{r.type}</div>
                      <div className="text-[11px] text-[#64748B] capitalize">{r.authority_type}</div>
                    </td>
                    <td className="py-3 px-4 font-mono">
                      {r.thr_warning !== null ? (
                        <span>
                          {r.thr_warning} / {r.thr_high} / {r.thr_critical}{' '}
                          <span className="text-[#64748B]">({r.direction})</span>
                        </span>
                      ) : (
                        <span className="text-[#64748B]">Advisory</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      {r.type === 'legal' ? (
                        <span className="px-2 py-0.5 rounded-full bg-blue-50 text-[#2563EB] text-[11px]">Advisory</span>
                      ) : r.latest_evaluation ? (
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${
                            r.latest_evaluation.status === 'INSUFFICIENT_INFORMATION'
                              ? 'bg-slate-100 text-[#64748B]'
                              : r.latest_evaluation.status === 'NOT_EVALUATED'
                              ? 'bg-slate-100 text-slate-500'
                              : r.latest_evaluation.status === 'NORMAL'
                              ? 'bg-green-50 text-[#16A34A]'
                              : 'bg-red-50 text-[#DC2626]'
                          }`}
                        >
                          {r.latest_evaluation.status === 'INSUFFICIENT_INFORMATION'
                            ? 'Insufficient Information'
                            : r.latest_evaluation.status === 'NOT_EVALUATED'
                            ? 'Formula pending'
                            : `${r.latest_evaluation.status} (${r.latest_evaluation.actual_value})`}
                        </span>
                      ) : (
                        <span className="text-[#64748B]">Active</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                      {!(r.is_mandatory && r.authority_type === 'government') && r.thr_warning !== null && (
                        <button
                          type="button"
                          onClick={() => {
                            setEditingRule(r);
                            setEditThresholds({
                              w: String(r.thr_warning),
                              h: String(r.thr_high),
                              c: String(r.thr_critical),
                              boost: r.priority_boost,
                            });
                            setRuleErr('');
                          }}
                          className="text-[#2563EB] hover:underline font-medium"
                        >
                          Edit
                        </button>
                      )}
                      {r.is_mandatory && r.authority_type === 'internal' && (
                        <button
                          type="button"
                          onClick={() => handleResetRule(r.rule_id)}
                          title="Reset to default thresholds"
                          className="text-[#64748B] hover:text-[#0F172A] inline-flex items-center gap-0.5"
                        >
                          <RotateCcw className="w-3 h-3" /> Reset
                        </button>
                      )}
                      {/* Delete button is NEVER shown on mandatory rules */}
                      {!r.is_mandatory && (
                        <button
                          type="button"
                          onClick={() => handleDeleteRule(r.rule_id)}
                          className="text-[#DC2626] hover:underline inline-flex items-center gap-0.5"
                        >
                          <Trash2 className="w-3 h-3" /> Delete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          </div>
        </div>
      )}

      {tab === 'notifications' && appSettings && (
        <form onSubmit={handleSaveSettings} className="vm-card p-6 max-w-xl space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold">Email Alert Settings</h2>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                appSettings.smtp_configured ? 'bg-green-50 text-[#16A34A]' : 'bg-slate-100 text-[#64748B]'
              }`}
            >
              {appSettings.smtp_configured ? `SMTP Active (${appSettings.smtp_host})` : 'Email disabled (no SMTP in .env)'}
            </span>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Alert Recipient Email(s)</label>
            <input
              type="text"
              value={appSettings.alert_email_to}
              onChange={(e) => setAppSettings({ ...appSettings, alert_email_to: e.target.value })}
              placeholder="founder@example.com"
              className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Minimum Severity for Email Summary</label>
            <select
              value={appSettings.email_min_severity}
              onChange={(e) => setAppSettings({ ...appSettings, email_min_severity: e.target.value as any })}
              className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm bg-white"
            >
              <option value="WARNING">WARNING and above</option>
              <option value="HIGH">HIGH and above (default)</option>
              <option value="CRITICAL">CRITICAL only</option>
            </select>
          </div>

          {appSettings.last_email_error && (
            <div className="p-3 rounded-xl bg-red-50 text-xs text-[#DC2626]">
              Email not sent — {appSettings.last_email_error}
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button type="submit" className="px-4 py-2 rounded-xl bg-[#2563EB] text-white text-xs font-semibold">
              Save Notification Settings
            </button>
            <button
              type="button"
              onClick={handleSendTestEmail}
              className="px-4 py-2 rounded-xl border border-[#DBE7F5] text-xs font-semibold flex items-center gap-1.5 hover:bg-[#F5F8FD]"
            >
              <Send className="w-3.5 h-3.5" /> Send test email
            </button>
          </div>
          {settingsMsg && <div className="text-xs text-[#16A34A]">{settingsMsg}</div>}
          {testEmailStatus && <div className="text-xs text-[#0F172A]">{testEmailStatus}</div>}
        </form>
      )}

      {tab === 'ai' && appSettings && (
        <form onSubmit={handleSaveSettings} className="vm-card p-6 max-w-xl space-y-4">
          <h2 className="text-base font-semibold">AI & External Links</h2>
          <div>
            <label className="block text-xs font-medium mb-1">Default AI Assistant</label>
            <select
              value={appSettings.default_ai_provider}
              onChange={(e) => setAppSettings({ ...appSettings, default_ai_provider: e.target.value as any })}
              className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm bg-white"
            >
              <option value="chatgpt">ChatGPT</option>
              <option value="gemini">Google Gemini</option>
              <option value="claude">Anthropic Claude</option>
              <option value="ideabuddy">IdeaBuddy / Custom</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">IdeaBuddy / Custom AI URL</label>
            <input
              type="url"
              value={appSettings.ideabuddy_url}
              onChange={(e) => setAppSettings({ ...appSettings, ideabuddy_url: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm"
            />
          </div>
          <button type="submit" className="px-4 py-2 rounded-xl bg-[#2563EB] text-white text-xs font-semibold">
            Save AI Settings
          </button>
          {settingsMsg && <div className="text-xs text-[#16A34A]">{settingsMsg}</div>}
        </form>
      )}

      {/* Add Rule Modal */}
      {showAdd && (
        <div className="fixed inset-0 !mt-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl border border-[#DBE7F5] shadow-2xl max-w-lg w-full p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-semibold">Add Government or Company Rule</h3>
              <button type="button" onClick={() => setShowAdd(false)} className="text-[#64748B]">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleAddRule} className="space-y-3 text-xs">
              <div>
                <label className="block font-medium mb-1">Rule Name *</label>
                <input
                  required
                  value={newRule.name}
                  onChange={(e) => setNewRule({ ...newRule, name: e.target.value })}
                  placeholder="e.g. Statutory Reserve Margin Minimum"
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium mb-1">Rule Type *</label>
                  <select
                    value={newRule.type}
                    onChange={(e) => setNewRule({ ...newRule, type: e.target.value as any })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] bg-white"
                  >
                    <option value="government">Government rule</option>
                    <option value="company">Company rule</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium mb-1">Category *</label>
                  <select
                    value={newRule.category}
                    onChange={(e) => setNewRule({ ...newRule, category: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] bg-white"
                  >
                    <option>Financial Management</option>
                    <option>Cost and Expense</option>
                    <option>Pricing and Revenue</option>
                    <option>Cash Flow and Survival</option>
                    <option>Marketing and Customer</option>
                    <option>Operational Efficiency</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium mb-1">Input Metric *</label>
                  <select
                    value={newRule.input_metric}
                    onChange={(e) => setNewRule({ ...newRule, input_metric: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] bg-white"
                  >
                    {metrics.map((m) => (
                      <option key={m.key} value={m.key}>
                        {m.label} ({m.unit})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block font-medium mb-1">Alert Direction *</label>
                  <select
                    value={newRule.direction}
                    onChange={(e) => setNewRule({ ...newRule, direction: e.target.value as any })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] bg-white"
                  >
                    <option value="min">Alert when BELOW (min)</option>
                    <option value="max">Alert when ABOVE (max)</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block font-medium mb-1">Warning</label>
                  <input
                    type="number"
                    step="any"
                    required
                    value={newRule.thr_warning}
                    onChange={(e) => setNewRule({ ...newRule, thr_warning: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">High</label>
                  <input
                    type="number"
                    step="any"
                    required
                    value={newRule.thr_high}
                    onChange={(e) => setNewRule({ ...newRule, thr_high: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">Critical</label>
                  <input
                    type="number"
                    step="any"
                    required
                    value={newRule.thr_critical}
                    onChange={(e) => setNewRule({ ...newRule, thr_critical: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
              </div>
              <div>
                <label className="block font-medium mb-1">Alert Message Template</label>
                <input
                  value={newRule.message_template}
                  onChange={(e) => setNewRule({ ...newRule, message_template: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                />
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div className="col-span-2">
                  <label className="block font-medium mb-1">Corrective Action</label>
                  <input
                    value={newRule.corrective_action}
                    onChange={(e) => setNewRule({ ...newRule, corrective_action: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">Priority Boost (0–3)</label>
                  <input
                    type="number"
                    min={0}
                    max={3}
                    value={newRule.priority_boost}
                    onChange={(e) => setNewRule({ ...newRule, priority_boost: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
              </div>
              {ruleErr && <div className="text-[#DC2626]">{ruleErr}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAdd(false)} className="px-4 py-2 rounded-xl border border-[#DBE7F5]">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 rounded-xl bg-[#2563EB] text-white font-semibold">
                  Create Rule
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Thresholds Modal */}
      {editingRule && (
        <div className="fixed inset-0 !mt-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl border border-[#DBE7F5] shadow-2xl max-w-md w-full p-6">
            <h3 className="text-base font-semibold mb-1">Edit Thresholds — {editingRule.rule_id}</h3>
            <p className="text-xs text-[#64748B] mb-4">{editingRule.name}</p>
            <form onSubmit={handleSaveEdit} className="space-y-3 text-xs">
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block font-medium mb-1">Warning</label>
                  <input
                    type="number"
                    step="any"
                    value={editThresholds.w}
                    onChange={(e) => setEditThresholds({ ...editThresholds, w: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">High</label>
                  <input
                    type="number"
                    step="any"
                    value={editThresholds.h}
                    onChange={(e) => setEditThresholds({ ...editThresholds, h: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
                <div>
                  <label className="block font-medium mb-1">Critical</label>
                  <input
                    type="number"
                    step="any"
                    value={editThresholds.c}
                    onChange={(e) => setEditThresholds({ ...editThresholds, c: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5]"
                  />
                </div>
              </div>
              {ruleErr && <div className="text-[#DC2626]">{ruleErr}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setEditingRule(null)} className="px-4 py-2 rounded-xl border border-[#DBE7F5]">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 rounded-xl bg-[#2563EB] text-white font-semibold">
                  Save
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

const StatBox: React.FC<{ label: string; value: number; color?: string }> = ({ label, value, color = 'text-[#0F172A]' }) => (
  <div className="vm-card p-4">
    <div className="text-xs text-[#64748B]">{label}</div>
    <div className={`text-2xl font-bold mt-1 ${color}`}>{value}</div>
  </div>
);
