import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCheck, ExternalLink, Filter } from 'lucide-react';
import { apiRequest } from '../api/client';
import { AlertItem, Company } from '../types';

interface AlertsPageProps {
  company: Company | null;
  alerts: AlertItem[];
  onRefresh: () => void;
}

export const AlertsPage: React.FC<AlertsPageProps> = ({ company, alerts, onRefresh }) => {
  const navigate = useNavigate();
  const [sevFilter, setSevFilter] = useState('ALL');
  const [authFilter, setAuthFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ACTIVE');
  const [busy, setBusy] = useState(false);

  const filtered = useMemo(() => {
    return alerts.filter((a) => {
      if (statusFilter === 'ACTIVE' && a.status === 'superseded') return false;
      if (statusFilter === 'NEW' && a.status !== 'new') return false;
      if (sevFilter !== 'ALL' && a.severity !== sevFilter) return false;
      if (authFilter !== 'ALL' && a.authority_type !== authFilter) return false;
      return true;
    });
  }, [alerts, sevFilter, authFilter, statusFilter]);

  const markRead = async (id: number) => {
    await apiRequest(`/alerts/${id}/read`, { method: 'POST' });
    onRefresh();
  };

  const markAllRead = async () => {
    if (!company) return;
    setBusy(true);
    try {
      await apiRequest(`/alerts/read-all?company_id=${company.id}`, { method: 'POST' });
      onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const sevStyles = (sev: string) => {
    if (sev === 'CRITICAL') return 'bg-red-50 text-[#DC2626] border-red-200';
    if (sev === 'HIGH') return 'bg-orange-50 text-[#F97316] border-orange-200';
    return 'bg-yellow-50 text-amber-700 border-yellow-200';
  };

  return (
    <div className="space-y-5">
      <div className="vm-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Live Business Alerts</h1>
          <p className="text-sm text-[#64748B]">
            Prioritised notifications from the Business Rules Engine ({filtered.length} shown).
          </p>
        </div>
        <button
          type="button"
          disabled={busy || !alerts.some((a) => a.status === 'new')}
          onClick={markAllRead}
          className="px-4 py-2 rounded-xl border border-[#DBE7F5] bg-white text-xs font-semibold hover:bg-[#F5F8FD] disabled:opacity-40 flex items-center gap-2"
        >
          <CheckCheck className="w-4 h-4 text-[#16A34A]" />
          Mark all as read
        </button>
      </div>

      {/* Filters */}
      <div className="vm-card p-4 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1.5 text-xs font-medium text-[#64748B]">
          <Filter className="w-3.5 h-3.5" /> Filters:
        </div>
        <select
          value={sevFilter}
          onChange={(e) => setSevFilter(e.target.value)}
          className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs bg-white"
        >
          <option value="ALL">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="WARNING">Warning</option>
        </select>
        <select
          value={authFilter}
          onChange={(e) => setAuthFilter(e.target.value)}
          className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs bg-white"
        >
          <option value="ALL">All Authorities</option>
          <option value="government">Government</option>
          <option value="company">Company Policy</option>
          <option value="internal">Internal Assumption</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs bg-white"
        >
          <option value="ACTIVE">Active (New & Read)</option>
          <option value="NEW">Unread Only</option>
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="vm-card p-10 text-center text-sm text-[#64748B]">
          No alerts match the selected filters.
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((a) => (
            <div
              key={a.id}
              className={`vm-card p-5 border-l-4 ${
                a.severity === 'CRITICAL'
                  ? 'border-l-[#DC2626]'
                  : a.severity === 'HIGH'
                  ? 'border-l-[#F97316]'
                  : 'border-l-[#EAB308]'
              }`}
            >
              <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`px-2.5 py-0.5 text-[11px] font-semibold rounded-full border ${sevStyles(a.severity)}`}>
                      {a.severity}
                    </span>
                    <span className="px-2.5 py-0.5 text-[11px] font-medium rounded-full bg-slate-100 capitalize">
                      {a.authority_type}
                    </span>
                    <span className="text-[11px] text-[#64748B] font-mono">{a.rule_id}</span>
                    <span className="text-[11px] font-semibold text-[#2563EB]">
                      Priority {a.priority_score}
                    </span>
                    {a.status === 'new' && (
                      <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-[#2563EB] text-white">
                        NEW
                      </span>
                    )}
                  </div>

                  <h3 className="text-sm font-semibold text-[#0F172A] flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-[#F97316]" />
                    {a.title}
                  </h3>
                  <p className="text-xs text-[#0F172A]">{a.message}</p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2 pt-1 text-xs text-[#64748B]">
                    {a.financial_impact && (
                      <div>
                        <span className="font-semibold text-[#0F172A]">Why it matters:</span> {a.financial_impact}
                      </div>
                    )}
                    {a.corrective_action && (
                      <div>
                        <span className="font-semibold text-[#0F172A]">Recommended action:</span> {a.corrective_action}
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex md:flex-col items-end gap-2 shrink-0">
                  {a.field_link && (
                    <button
                      type="button"
                      onClick={() => navigate(a.field_link!)}
                      className="px-3.5 py-1.5 rounded-xl bg-[#2563EB] text-white text-xs font-medium hover:bg-blue-700 flex items-center gap-1.5"
                    >
                      Go to field <ExternalLink className="w-3.5 h-3.5" />
                    </button>
                  )}
                  {a.status === 'new' && (
                    <button
                      type="button"
                      onClick={() => markRead(a.id)}
                      className="px-3 py-1.5 rounded-xl border border-[#DBE7F5] text-xs font-medium hover:bg-[#F5F8FD]"
                    >
                      Mark read
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
