import React, { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  IndianRupee,
  Play,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import { formatINR } from '../api/client';
import { AlertItem, BusinessEntry, Company, SimulationRecord } from '../types';

interface DashboardPageProps {
  company: Company | null;
  latestEntry: BusinessEntry | null;
  latestSim: SimulationRecord | null;
  alerts: AlertItem[];
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  company,
  latestEntry,
  latestSim,
  alerts,
}) => {
  const navigate = useNavigate();

  const suggestionText = useMemo(() => {
    if (!company) return 'Create or select a company from the top selector to begin.';
    if (!company.simulation_ready) {
      return 'Complete Company Details and Financial Details in Company Setup to unlock simulation readiness.';
    }
    if (!latestEntry) {
      return 'Your company setup is ready. Submit an entry from Laptop A (/entry) or run a simulation directly.';
    }
    const critical = alerts.filter((a) => a.severity === 'CRITICAL' && a.status !== 'superseded').length;
    if (critical > 0) {
      return `Attention needed: ${critical} critical alert(s) detected. Review top alerts below or test scenarios in Simulation Centre.`;
    }
    return 'All core details are active. Run a fresh Monte Carlo simulation or refine pricing and costs.';
  }, [company, latestEntry, alerts]);

  const activeAlerts = useMemo(
    () => alerts.filter((a) => a.status === 'new' || a.status === 'read').slice(0, 6),
    [alerts]
  );

  const calc = latestEntry?.calculated || {};
  const openAlertsCount = alerts.filter((a) => a.status === 'new').length;
  const viability = latestSim?.viability ?? company?.latest_viability ?? null;

  const badgeClass = (sev: string) => {
    if (sev === 'CRITICAL') return 'bg-red-50 text-[#DC2626] border-red-200';
    if (sev === 'HIGH') return 'bg-orange-50 text-[#F97316] border-orange-200';
    return 'bg-yellow-50 text-amber-700 border-yellow-200';
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & Action */}
      <div className="vm-card p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-bold text-[#0F172A]">
              {company ? `${company.name} — Executive Overview` : 'VentureMind AI Dashboard'}
            </h1>
            {company && (
              <span className="px-2.5 py-0.5 text-xs font-medium rounded-full bg-[#2563EB]/10 text-[#2563EB]">
                {company.company_state === 'launched' ? 'Launched' : 'Pre-launch'}
              </span>
            )}
          </div>
          <p className="text-sm text-[#64748B] flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-[#0D9488] shrink-0" />
            <span>{suggestionText}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => navigate('/setup')}
            className="px-4 py-2.5 rounded-xl border border-[#DBE7F5] bg-white text-sm font-medium hover:bg-[#F5F8FD]"
          >
            Company Setup ({company?.setup_progress_pct ?? 0}%)
          </button>
          <button
            type="button"
            onClick={() => navigate('/simulation')}
            className="px-5 py-2.5 rounded-xl bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 flex items-center gap-2 shadow-sm"
          >
            <Play className="w-4 h-4" />
            Run Simulation
          </button>
        </div>
      </div>

      {/* Setup Progress Bar */}
      {company && (
        <div className="vm-card p-5">
          <div className="flex items-center justify-between text-sm mb-2">
            <span className="font-semibold text-[#0F172A]">Company Setup Progress</span>
            <span className="font-semibold text-[#2563EB]">{company.setup_progress_pct}%</span>
          </div>
          <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-[#2563EB] rounded-full transition-all duration-300"
              style={{ width: `${Math.min(100, company.setup_progress_pct)}%` }}
            />
          </div>
        </div>
      )}

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="vm-card p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B] mb-1">
            <span>Latest Sales</span>
            <IndianRupee className="w-4 h-4 text-[#2563EB]" />
          </div>
          <div className="text-xl font-bold text-[#0F172A]">
            {latestEntry ? formatINR(latestEntry.sales_revenue) : '—'}
          </div>
          <div className="text-[11px] text-[#64748B] mt-1">
            {latestEntry ? `${latestEntry.units_sold} units (${latestEntry.period_type})` : 'No entry yet'}
          </div>
        </div>

        <div className="vm-card p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B] mb-1">
            <span>Total Expenses</span>
            <TrendingUp className="w-4 h-4 text-[#64748B]" />
          </div>
          <div className="text-xl font-bold text-[#0F172A]">
            {calc.total_expenses !== undefined ? formatINR(calc.total_expenses) : '—'}
          </div>
          <div className="text-[11px] text-[#64748B] mt-1">Fixed + variable + marketing</div>
        </div>

        <div className="vm-card p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B] mb-1">
            <span>Estimated Profit</span>
            <IndianRupee className="w-4 h-4 text-[#16A34A]" />
          </div>
          <div
            className={`text-xl font-bold ${
              (calc.estimated_profit ?? 0) < 0 ? 'text-[#DC2626]' : 'text-[#16A34A]'
            }`}
          >
            {calc.estimated_profit !== undefined ? formatINR(calc.estimated_profit) : '—'}
          </div>
          <div className="text-[11px] text-[#64748B] mt-1">
            Margin: {calc.profit_margin_pct !== null && calc.profit_margin_pct !== undefined ? `${calc.profit_margin_pct}%` : '—'}
          </div>
        </div>

        <div className="vm-card p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B] mb-1">
            <span>Viability Score</span>
            <ShieldCheck className="w-4 h-4 text-[#0D9488]" />
          </div>
          <div className="text-xl font-bold text-[#0F172A]">
            {viability !== null ? `${viability} / 100` : '—'}
          </div>
          <div className="text-[11px] text-[#64748B] mt-1">
            {latestSim?.results?.scoring?.risk_classification
              ? `${latestSim.results.scoring.risk_classification} Risk`
              : 'Run simulation to score'}
          </div>
        </div>

        <div className="vm-card p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B] mb-1">
            <span>Open Alerts</span>
            <AlertTriangle className="w-4 h-4 text-[#DC2626]" />
          </div>
          <div className="text-xl font-bold text-[#0F172A]">{openAlertsCount}</div>
          <div className="text-[11px] text-[#64748B] mt-1">Sorted by BRE priority</div>
        </div>
      </div>

      {/* Top Alerts */}
      <div className="vm-card p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-semibold text-[#0F172A]">Top Priority Business Alerts</h2>
            <p className="text-xs text-[#64748B]">
              Ranked by Business Rules Engine priority (Severity × Authority + Boost)
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/alerts')}
            className="text-xs font-semibold text-[#2563EB] hover:underline flex items-center gap-1"
          >
            View all alerts <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {activeAlerts.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#64748B] bg-[#F5F8FD] rounded-xl border border-dashed border-[#DBE7F5]">
            No active alerts for this company yet. Submit an entry on <code className="font-mono text-xs">/entry</code> to trigger live rule checks.
          </div>
        ) : (
          <div className="space-y-3">
            {activeAlerts.map((alert) => (
              <div
                key={alert.id}
                className="p-4 rounded-xl border border-[#DBE7F5] bg-white hover:bg-[#F5F8FD]/60 transition-colors flex flex-col md:flex-row md:items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`px-2 py-0.5 text-[11px] font-semibold rounded-full border ${badgeClass(alert.severity)}`}>
                      {alert.severity}
                    </span>
                    <span className="px-2 py-0.5 text-[11px] font-medium rounded-full bg-slate-100 text-[#0F172A] capitalize">
                      {alert.authority_type}
                    </span>
                    <span className="text-xs font-semibold text-[#0F172A]">{alert.title}</span>
                    <span className="text-[11px] text-[#64748B]">Priority {alert.priority_score}</span>
                  </div>
                  <p className="text-xs text-[#0F172A]">{alert.message}</p>
                  {alert.corrective_action && (
                    <p className="text-xs text-[#64748B]">
                      <span className="font-medium text-[#0F172A]">Action:</span> {alert.corrective_action}
                    </p>
                  )}
                </div>

                {alert.field_link && (
                  <button
                    type="button"
                    onClick={() => navigate(alert.field_link!)}
                    className="shrink-0 px-3 py-1.5 rounded-lg border border-[#DBE7F5] text-xs font-medium text-[#2563EB] hover:bg-[#2563EB] hover:text-white transition-colors"
                  >
                    Go to field
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
