import React, { useEffect, useState } from 'react';
import { FileBarChart2, History, Printer } from 'lucide-react';
import { apiRequest, formatINR, formatINRCompact } from '../api/client';
import { AlertItem, BusinessEntry, Company, SimulationRecord } from '../types';

interface ReportsPageProps {
  company: Company | null;
  latestEntry: BusinessEntry | null;
  latestSim: SimulationRecord | null;
  alerts: AlertItem[];
}

export const ReportsPage: React.FC<ReportsPageProps> = ({
  company,
  latestEntry,
  latestSim,
  alerts,
}) => {
  const [simHistory, setSimHistory] = useState<SimulationRecord[]>([]);
  const [selectedSimId, setSelectedSimId] = useState<number | null>(null);

  useEffect(() => {
    if (!company) {
      setSimHistory([]);
      setSelectedSimId(null);
      return;
    }
    apiRequest<SimulationRecord[]>(`/companies/${company.id}/simulations`)
      .then((rows) => {
        setSimHistory(rows);
        if (rows.length > 0) {
          setSelectedSimId((prev) => (prev && rows.some((r) => r.id === prev) ? prev : rows[0].id));
        } else {
          setSelectedSimId(null);
        }
      })
      .catch(() => {});
  }, [company?.id, latestSim?.id]);

  const activeSim = simHistory.find((s) => s.id === selectedSimId) || latestSim;

  if (!company || !activeSim) {
    return (
      <div className="vm-card p-12 text-center space-y-3">
        <FileBarChart2 className="w-10 h-10 text-[#64748B] mx-auto" />
        <h2 className="text-base font-semibold text-[#0F172A]">Executive Simulation Report</h2>
        <p className="text-sm text-[#64748B]">
          No report data yet — submit an entry and run a simulation.
        </p>
      </div>
    );
  }

  const res = activeSim.results;
  const activeAlerts = alerts.filter((a) => a.status !== 'superseded').slice(0, 10);

  return (
    <div className="space-y-6">
      <div className="vm-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">
            {company.name} — Startup Validation &amp; Simulation Report
          </h1>
          <p className="text-xs text-[#64748B]">
            {company.industry || 'General'} · {company.location || 'India'} · Simulation #{activeSim.id} ({new Date(activeSim.created_at).toLocaleString()})
          </p>
        </div>
        <button
          type="button"
          onClick={() => window.print()}
          className="no-print px-4 py-2.5 rounded-xl bg-[#2563EB] text-white text-xs font-semibold hover:bg-blue-700 flex items-center gap-2"
        >
          <Printer className="w-4 h-4" /> Download Report (Print / PDF)
        </button>
      </div>

      {/* 4 KPI Cards from real data */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="vm-card p-4">
          <div className="text-xs text-[#64748B]">Expected Horizon Revenue</div>
          <div className="text-xl font-bold mt-1">{formatINRCompact(res.expected_revenue)}</div>
        </div>
        <div className="vm-card p-4">
          <div className="text-xs text-[#64748B]">Modeled Success Probability</div>
          <div className="text-xl font-bold text-[#16A34A] mt-1">{res.success_probability}%</div>
        </div>
        <div className="vm-card p-4">
          <div className="text-xs text-[#64748B]">Viability Score</div>
          <div className="text-xl font-bold text-[#2563EB] mt-1">{activeSim.viability} / 100</div>
        </div>
        <div className="vm-card p-4">
          <div className="text-xs text-[#64748B]">Max Potential Loss (P5)</div>
          <div className="text-xl font-bold text-[#DC2626] mt-1">{formatINRCompact(res.max_potential_loss)}</div>
        </div>
      </div>

      {/* Simulation History */}
      {simHistory.length > 0 && (
        <div className="vm-card p-5 space-y-3 no-print">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <History className="w-4 h-4 text-[#2563EB]" />
            <span>Simulation Run History ({simHistory.length})</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[#DBE7F5] text-[#64748B]">
                  <th className="py-2 pr-3 font-medium">Run #</th>
                  <th className="py-2 pr-3 font-medium">Date</th>
                  <th className="py-2 pr-3 font-medium">Horizon / Runs</th>
                  <th className="py-2 pr-3 font-medium">Expected Revenue</th>
                  <th className="py-2 pr-3 font-medium">Success Prob</th>
                  <th className="py-2 pr-3 font-medium">Viability</th>
                  <th className="py-2 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {simHistory.map((s) => (
                  <tr key={s.id} className={s.id === activeSim.id ? 'bg-[#EEF4FF]/60' : ''}>
                    <td className="py-2 pr-3 font-mono">#{s.id}</td>
                    <td className="py-2 pr-3">{new Date(s.created_at).toLocaleString()}</td>
                    <td className="py-2 pr-3">{s.results.horizon_months}m / {s.results.num_runs.toLocaleString()}</td>
                    <td className="py-2 pr-3 font-medium">{formatINRCompact(s.results.expected_revenue)}</td>
                    <td className="py-2 pr-3">{s.results.success_probability}%</td>
                    <td className="py-2 pr-3 font-semibold text-[#2563EB]">{s.viability} / 100</td>
                    <td className="py-2 text-right">
                      <button
                        type="button"
                        onClick={() => setSelectedSimId(s.id)}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-medium ${
                          s.id === activeSim.id
                            ? 'bg-[#2563EB] text-white'
                            : 'border border-[#DBE7F5] text-[#0F172A] hover:bg-[#F5F8FD]'
                        }`}
                      >
                        {s.id === activeSim.id ? 'Viewing' : 'View Report'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Latest Entry Summary */}
      {latestEntry && (
        <div className="vm-card p-5 space-y-3">
          <h2 className="text-sm font-semibold">Latest Entry Inputs ({latestEntry.period_type})</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div><span className="text-[#64748B]">Units Sold:</span> <strong>{latestEntry.units_sold}</strong></div>
            <div><span className="text-[#64748B]">Sales Revenue:</span> <strong>{formatINR(latestEntry.sales_revenue)}</strong></div>
            <div><span className="text-[#64748B]">Fixed Costs:</span> <strong>{formatINR(latestEntry.fixed_costs)}</strong></div>
            <div><span className="text-[#64748B]">Variable Costs:</span> <strong>{formatINR(latestEntry.variable_costs)}</strong></div>
            <div><span className="text-[#64748B]">Selling Price:</span> <strong>{formatINR(latestEntry.current_price)}</strong></div>
            <div><span className="text-[#64748B]">Unit Cost:</span> <strong>{formatINR(latestEntry.production_cost_per_unit)}</strong></div>
            <div><span className="text-[#64748B]">Current Demand:</span> <strong>{latestEntry.current_demand}</strong></div>
            <div><span className="text-[#64748B]">Expected Demand:</span> <strong>{latestEntry.expected_demand}</strong></div>
          </div>
        </div>
      )}

      {/* Active Alerts */}
      <div className="vm-card p-5 space-y-3">
        <h2 className="text-sm font-semibold">Top Rule Alerts ({activeAlerts.length})</h2>
        {activeAlerts.length === 0 ? (
          <div className="text-xs text-[#64748B]">No active rule alerts.</div>
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {activeAlerts.map((a) => (
              <div key={a.id} className="py-2.5">
                <div className="font-semibold">
                  [{a.severity}] {a.title} <span className="text-[#64748B] font-normal">({a.rule_id})</span>
                </div>
                <div className="text-[#64748B]">{a.message}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Assumptions & Disclaimer */}
      <div className="vm-card p-5 space-y-2 text-xs text-[#64748B]">
        <div className="font-semibold text-[#0F172A]">Assumptions &amp; Disclaimer</div>
        <div>
          Horizon: {res.horizon_months} months · Runs: {res.num_runs} · Break-even: {res.break_even_units_month ?? 'N/A'} units/mo · Payback month: {res.payback_month_median ?? 'Not reached'}
        </div>
        <div className="pt-1 font-medium text-[#0F172A]">{res.disclaimer}</div>
      </div>
    </div>
  );
};
