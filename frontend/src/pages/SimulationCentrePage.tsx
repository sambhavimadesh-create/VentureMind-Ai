import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ChevronDown,
  ChevronUp,
  Copy,
  Download,
  Edit3,
  ExternalLink,
  Info,
  Play,
  Search,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiRequest, formatINR, formatINRCompact } from '../api/client';
import { CompanyMap } from '../components/CompanyMap';
import { AppSettingsData, Company, SimulationRecord } from '../types';

interface SimulationCentrePageProps {
  company: Company | null;
  latestSim: SimulationRecord | null;
  onSimCompleted: (sim: SimulationRecord) => void;
}

export const SimulationCentrePage: React.FC<SimulationCentrePageProps> = ({
  company,
  latestSim,
  onSimCompleted,
}) => {
  const navigate = useNavigate();
  const [sim, setSim] = useState<SimulationRecord | null>(latestSim);
  const [running, setRunning] = useState(false);
  const [err, setErr] = useState('');

  // Simulation parameters (Section 8.1)
  const [horizonMonths, setHorizonMonths] = useState<12 | 24 | 36>(36);
  const [numRuns, setNumRuns] = useState(10000);
  const [growthRate, setGrowthRate] = useState<number>(15);
  const [useCustomGrowth, setUseCustomGrowth] = useState(false);
  const [marketUncertainty, setMarketUncertainty] = useState(20);
  const [demandMultiplier, setDemandMultiplier] = useState(100);
  const [marketingBudget, setMarketingBudget] = useState<string>('');
  const [supplyCostChange, setSupplyCostChange] = useState(0);
  const [competitorCut, setCompetitorCut] = useState(0);
  const [availableCapital, setAvailableCapital] = useState<string>('');
  const [sellingPrice, setSellingPrice] = useState<string>('');
  const [useProposedPrice, setUseProposedPrice] = useState(false);
  const [randomSeed, setRandomSeed] = useState<string>('');

  const [showAssumptions, setShowAssumptions] = useState(false);
  const [scenarioTab, setScenarioTab] = useState<'revenue' | 'profit' | 'risk'>('revenue');

  // AI Suggestions panel — MUST be collapsed by default and NEVER opened automatically
  const [aiOpen, setAiOpen] = useState(false);
  const [aiPrompt, setAiPrompt] = useState('');
  const [aiEditing, setAiEditing] = useState(false);
  const [aiGenerating, setAiGenerating] = useState(false);
  const [aiProvider, setAiProvider] = useState<'chatgpt' | 'gemini' | 'claude' | 'ideabuddy'>('chatgpt');
  const [ideabuddyUrl, setIdeabuddyUrl] = useState('https://ideabuddy.com/');
  const [copiedMsg, setCopiedMsg] = useState('');
  const [webLinks, setWebLinks] = useState<Array<{ label: string; url: string }>>([]);
  const [loadingWeb, setLoadingWeb] = useState(false);

  useEffect(() => {
    setSim(latestSim);
  }, [latestSim?.id]);

  useEffect(() => {
    setAiPrompt('');
    setWebLinks([]);
  }, [company?.id]);

  useEffect(() => {
    apiRequest<AppSettingsData>('/settings')
      .then((s) => {
        setAiProvider(s.default_ai_provider || 'chatgpt');
        if (s.ideabuddy_url) setIdeabuddyUrl(s.ideabuddy_url);
      })
      .catch(() => {});
  }, []);

  const handleRunSimulation = async () => {
    if (!company) return;
    setRunning(true);
    setErr('');
    try {
      const params: Record<string, any> = {
        horizon_months: horizonMonths,
        num_runs: numRuns,
        market_uncertainty_pct: marketUncertainty,
        demand_multiplier_pct: demandMultiplier,
        supply_cost_change_pct: supplyCostChange,
        competitor_cut_pct: competitorCut,
        use_proposed_price: useProposedPrice,
      };
      if (useCustomGrowth) params.annual_growth_rate_pct = growthRate;
      if (marketingBudget !== '') params.marketing_budget = Number(marketingBudget);
      if (availableCapital !== '') params.available_capital = Number(availableCapital);
      if (sellingPrice !== '') params.selling_price = Number(sellingPrice);
      if (randomSeed !== '') params.random_seed = Number(randomSeed);

      const res = await apiRequest<SimulationRecord>('/simulations', {
        method: 'POST',
        body: JSON.stringify({ company_id: company.id, params }),
      });
      setSim(res);
      onSimCompleted(res);
    } catch (e: any) {
      setErr(e.message || 'Simulation failed.');
    } finally {
      setRunning(false);
    }
  };

  const handleGeneratePrompt = async () => {
    if (!company) return;
    setAiGenerating(true);
    setCopiedMsg('');
    try {
      const res = await apiRequest<{ prompt: string }>('/ai/prompt', {
        method: 'POST',
        body: JSON.stringify({ company_id: company.id, simulation_id: sim?.id || null }),
      });
      setAiPrompt(res.prompt);
      setAiEditing(false);
    } finally {
      setAiGenerating(false);
    }
  };

  const handleOpenAi = async () => {
    if (!aiPrompt) return;
    try {
      await navigator.clipboard.writeText(aiPrompt);
      setCopiedMsg('Prompt copied');
      setTimeout(() => setCopiedMsg(''), 3000);
    } catch {
      // ignore clipboard denial
    }

    let url = 'https://chatgpt.com/';
    if (aiProvider === 'chatgpt') {
      url =
        aiPrompt.length < 1800
          ? `https://chatgpt.com/?q=${encodeURIComponent(aiPrompt)}`
          : 'https://chatgpt.com/';
    } else if (aiProvider === 'gemini') {
      url = 'https://gemini.google.com/app';
    } else if (aiProvider === 'claude') {
      url = 'https://claude.ai/new';
    } else {
      url = ideabuddyUrl || 'https://ideabuddy.com/';
    }
    window.open(url, '_blank', 'noopener,noreferrer');
  };

  const handleExploreWeb = async () => {
    if (!company) return;
    setLoadingWeb(true);
    try {
      const res = await apiRequest<{ links: Array<{ label: string; url: string }> }>(
        `/ai/web-references?company_id=${company.id}`
      );
      setWebLinks(res.links || []);
    } finally {
      setLoadingWeb(false);
    }
  };

  if (!company) {
    return (
      <div className="vm-card p-8 text-center text-sm text-[#64748B]">
        Select a company from the top dropdown to open its Simulation Centre.
      </div>
    );
  }

  const res = sim?.results;
  const scoring = res?.scoring;
  const forecast = res?.forecast_series || [];
  const lastForecast = forecast[forecast.length - 1];

  const gaugePct = scoring ? scoring.overall_risk_pct : 0;
  const gaugeColor =
    !scoring
      ? '#94A3B8'
      : scoring.risk_classification === 'Low'
      ? '#16A34A'
      : scoring.risk_classification === 'Moderate'
      ? '#EAB308'
      : '#DC2626';

  return (
    <div className="space-y-6">
      {/* Primary/Top Visual: Company Map (displays immediately) */}
      <CompanyMap company={company} simulation={sim} />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* LEFT COLUMN: Parameters + Assumptions + Collapsed AI Suggestions */}
        <div className="xl:col-span-4 space-y-5">
          <div className="vm-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-[#0F172A]">Simulation Parameters</h2>
              <span className="text-[11px] text-[#64748B]">NumPy Monte Carlo</span>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium mb-1">Simulation Period</label>
                <select
                  value={horizonMonths}
                  onChange={(e) => setHorizonMonths(Number(e.target.value) as 12 | 24 | 36)}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs bg-white"
                >
                  <option value={12}>1 Year (12 months)</option>
                  <option value={24}>2 Years (24 months)</option>
                  <option value={36}>3 Years (36 months)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Simulations</label>
                <input
                  type="number"
                  min={1000}
                  max={50000}
                  step={1000}
                  value={numRuns}
                  onChange={(e) => setNumRuns(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs"
                />
              </div>
            </div>

            {/* Growth override */}
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <label className="flex items-center gap-1.5 font-medium">
                  <input
                    type="checkbox"
                    checked={useCustomGrowth}
                    onChange={(e) => setUseCustomGrowth(e.target.checked)}
                  />
                  Override Annual Growth Rate
                </label>
                <span className="font-semibold text-[#2563EB]">
                  {useCustomGrowth ? `${growthRate}%` : 'Auto from entry'}
                </span>
              </div>
              <input
                type="range"
                min={-50}
                max={100}
                disabled={!useCustomGrowth}
                value={growthRate}
                onChange={(e) => setGrowthRate(Number(e.target.value))}
                className="w-full accent-[#2563EB]"
              />
            </div>

            <SliderField
              label="Market Uncertainty (Demand CV)"
              value={marketUncertainty}
              min={5}
              max={60}
              unit="%"
              onChange={setMarketUncertainty}
            />
            <SliderField
              label="Customer Demand Multiplier"
              value={demandMultiplier}
              min={50}
              max={150}
              unit="%"
              onChange={setDemandMultiplier}
            />
            <SliderField
              label="Supply Cost Change"
              value={supplyCostChange}
              min={-30}
              max={50}
              unit="%"
              onChange={setSupplyCostChange}
            />
            <SliderField
              label="Competitor Price Cut"
              value={competitorCut}
              min={0}
              max={30}
              unit="%"
              onChange={setCompetitorCut}
            />

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium mb-1">Available Capital (₹)</label>
                <input
                  type="number"
                  placeholder="From setup"
                  value={availableCapital}
                  onChange={(e) => setAvailableCapital(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Marketing (₹/mo)</label>
                <input
                  type="number"
                  placeholder="From entry"
                  value={marketingBudget}
                  onChange={(e) => setMarketingBudget(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Selling Price (₹)</label>
                <input
                  type="number"
                  placeholder="From entry"
                  value={sellingPrice}
                  onChange={(e) => setSellingPrice(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Random Seed</label>
                <input
                  type="number"
                  placeholder="Optional"
                  value={randomSeed}
                  onChange={(e) => setRandomSeed(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs"
                />
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs text-[#64748B]">
              <input
                type="checkbox"
                checked={useProposedPrice}
                onChange={(e) => setUseProposedPrice(e.target.checked)}
              />
              Use proposed selling price from latest entry (if provided)
            </label>

            {err && <div className="text-xs text-[#DC2626]">{err}</div>}

            <button
              type="button"
              disabled={running}
              onClick={handleRunSimulation}
              className="w-full py-2.5 rounded-xl bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-50 flex items-center justify-center gap-2"
            >
              <Play className="w-4 h-4" />
              {running ? 'Running Simulation...' : 'Run Simulation'}
            </button>
          </div>

          {/* Expandable Assumptions Panel */}
          <div className="vm-card overflow-hidden">
            <button
              type="button"
              onClick={() => setShowAssumptions((s) => !s)}
              className="w-full px-5 py-3.5 flex items-center justify-between text-xs font-semibold text-[#0F172A] hover:bg-[#F5F8FD]"
            >
              <span className="flex items-center gap-2">
                <Info className="w-4 h-4 text-[#2563EB]" />
                Model Assumptions & Elasticities
              </span>
              {showAssumptions ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>
            {showAssumptions && (
              <div className="px-5 pb-4 text-xs text-[#64748B] space-y-1.5 border-t border-[#DBE7F5] pt-3">
                <div>• Demand shock: TruncatedNormal(1.0, CV={marketUncertainty}%, [0.3, 1.7])</div>
                <div>• Price & unit cost: Lognormal (σ_ln = 0.08 price, 0.10 unit cost + 0.3%/mo inflation)</div>
                <div>• Marketing elasticity: (Mkt / Base)^0.15</div>
                <div>• Competitor elasticity: (1 + price_gap)^(-1.2)</div>
                <div>• Tax, interest & depreciation excluded in v1</div>
              </div>
            )}
          </div>

          {/* AI SUGGESTIONS — Collapsed by default at bottom-left (Section 11) */}
          <div className="vm-card overflow-hidden border-[#0D9488]/30">
            <button
              type="button"
              onClick={() => setAiOpen((o) => !o)}
              className="w-full px-5 py-3.5 flex items-center justify-between text-sm font-semibold text-[#0F172A] bg-[#F5F8FD] hover:bg-slate-100"
            >
              <span className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-[#0D9488]" />
                AI Suggestions & Market Research
              </span>
              {aiOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>

            {aiOpen && (
              <div className="p-5 space-y-5 border-t border-[#DBE7F5]">
                {/* AI Business Guidance */}
                <div className="space-y-3">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                    AI Business Guidance
                  </div>
                  <button
                    type="button"
                    disabled={aiGenerating}
                    onClick={handleGeneratePrompt}
                    className="w-full py-2.5 px-4 rounded-xl bg-[#2563EB] text-white text-xs font-semibold hover:bg-blue-700 disabled:opacity-50"
                  >
                    {aiGenerating ? 'Generating Prompt...' : '✦ Generate AI Prompt ➔'}
                  </button>

                  <div className="rounded-xl bg-[#EEF4FF] border border-[#BFDBFE] p-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-[#1E3A8A]">Your Prompt Preview</span>
                      <button
                        type="button"
                        onClick={() => setAiEditing((e) => !e)}
                        className="text-xs text-[#2563EB] font-medium flex items-center gap-1 hover:underline"
                      >
                        <Edit3 className="w-3 h-3" /> {aiEditing ? 'Done' : 'Edit ✎'}
                      </button>
                    </div>
                    <textarea
                      rows={6}
                      readOnly={!aiEditing}
                      value={aiPrompt}
                      onChange={(e) => setAiPrompt(e.target.value)}
                      placeholder="A detailed prompt will appear here after generation..."
                      className="w-full bg-white/80 rounded-lg p-2.5 text-xs text-[#0F172A] border border-[#DBE7F5] outline-none resize-y"
                    />
                  </div>

                  {/* Separate Open ChatGPT button placed BELOW preview */}
                  <div className="flex items-center gap-2">
                    <select
                      value={aiProvider}
                      onChange={(e) => setAiProvider(e.target.value as any)}
                      className="px-2.5 py-2 rounded-xl border border-[#DBE7F5] text-xs bg-white"
                    >
                      <option value="chatgpt">ChatGPT</option>
                      <option value="gemini">Gemini</option>
                      <option value="claude">Claude</option>
                      <option value="ideabuddy">IdeaBuddy / Other</option>
                    </select>
                    <button
                      type="button"
                      disabled={!aiPrompt}
                      onClick={handleOpenAi}
                      className="flex-1 py-2 px-3 rounded-xl border border-[#2563EB] text-[#2563EB] text-xs font-semibold hover:bg-[#2563EB] hover:text-white disabled:opacity-40 flex items-center justify-center gap-1.5"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      Open {aiProvider === 'chatgpt' ? 'ChatGPT' : aiProvider === 'gemini' ? 'Gemini' : aiProvider === 'claude' ? 'Claude' : 'AI'} ↗
                    </button>
                  </div>
                  {copiedMsg && <div className="text-[11px] text-[#16A34A] font-medium">{copiedMsg}</div>}
                </div>

                {/* Market Research */}
                <div className="pt-4 border-t border-[#DBE7F5] space-y-2.5">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                    Market Research
                  </div>
                  <button
                    type="button"
                    disabled={loadingWeb}
                    onClick={handleExploreWeb}
                    className="w-full py-2.5 px-4 rounded-xl bg-[#0D9488] text-white text-xs font-semibold hover:bg-teal-700 flex items-center justify-center gap-2"
                  >
                    <Search className="w-3.5 h-3.5" />
                    {loadingWeb ? 'Building Search Links...' : '🔍 Explore Web References ↗'}
                  </button>
                  {webLinks.length > 0 && (
                    <div className="space-y-1.5 pt-1">
                      {webLinks.map((lnk) => (
                        <a
                          key={lnk.label}
                          href={lnk.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center justify-between px-3 py-2 rounded-lg bg-[#F5F8FD] border border-[#DBE7F5] text-xs text-[#0F172A] hover:border-[#0D9488]"
                        >
                          <span>{lnk.label}</span>
                          <ExternalLink className="w-3.5 h-3.5 text-[#0D9488]" />
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT COLUMN: Forecast Chart, Results, Risk Gauge, Insights, Scenarios, Sensitivity */}
        <div className="xl:col-span-8 space-y-5">
          {!res ? (
            <div className="vm-card p-10 text-center space-y-3">
              <TrendingUp className="w-10 h-10 text-[#2563EB] mx-auto" />
              <h3 className="text-base font-semibold">No Simulation Results Yet</h3>
              <p className="text-sm text-[#64748B] max-w-md mx-auto">
                Click <strong>Run Simulation</strong> on the left to execute 10,000 vectorised Monte Carlo paths using your company setup and latest entry.
              </p>
            </div>
          ) : (
            <>
              {/* Financial Forecast Chart */}
              <div className="vm-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                  <div>
                    <h2 className="text-base font-semibold text-[#0F172A]">
                      Financial Forecast — Cumulative Revenue
                    </h2>
                    <p className="text-xs text-[#64748B]">
                      {res.num_runs.toLocaleString()} Monte Carlo paths over {res.horizon_months} months (computed in {res.duration_ms} ms)
                    </p>
                  </div>
                  {lastForecast && (
                    <div className="flex flex-wrap gap-3 text-xs">
                      <span className="text-[#2563EB] font-semibold">Best (P90): {formatINRCompact(lastForecast.best_revenue)}</span>
                      <span className="text-[#16A34A] font-semibold">Expected (P50): {formatINRCompact(lastForecast.expected_revenue)}</span>
                      <span className="text-[#F97316] font-semibold">Worst (P10): {formatINRCompact(lastForecast.worst_revenue)}</span>
                    </div>
                  )}
                </div>

                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={forecast} margin={{ top: 8, right: 16, left: 12, bottom: 4 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748B' }} interval="preserveStartEnd" minTickGap={36} />
                      <YAxis tickFormatter={(v) => formatINRCompact(v)} tick={{ fontSize: 11, fill: '#64748B' }} width={76} />
                      <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                      <Legend />
                      <Line type="monotone" dataKey="best_revenue" name="Best Case (P90)" stroke="#2563EB" strokeWidth={2.5} dot={false} />
                      <Line type="monotone" dataKey="expected_revenue" name="Expected (P50)" stroke="#16A34A" strokeWidth={2.5} dot={false} />
                      <Line type="monotone" dataKey="worst_revenue" name="Worst Case (P10)" stroke="#F97316" strokeWidth={2.2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* 3 Big Metrics + Break-even + Disclaimer */}
              <div className="vm-card p-5 space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-4 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5]">
                    <div className="text-xs text-[#64748B]">Expected Cumulative Revenue</div>
                    <div className="text-2xl font-bold text-[#0F172A] mt-1">{formatINRCompact(res.expected_revenue)}</div>
                    <div className="text-[11px] text-[#64748B] mt-1">Mean across {res.num_runs.toLocaleString()} runs</div>
                  </div>
                  <div className="p-4 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5]">
                    <div className="text-xs text-[#64748B]">Modeled Success Probability</div>
                    <div className="text-2xl font-bold text-[#16A34A] mt-1">{res.success_probability}%</div>
                    <div className="text-[11px] text-[#64748B] mt-1">Profit &gt; 0 &amp; Cash never &lt; 0</div>
                  </div>
                  <div className="p-4 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5]">
                    <div className="text-xs text-[#64748B]">Maximum Potential Loss (P5)</div>
                    <div className="text-2xl font-bold text-[#DC2626] mt-1">{formatINRCompact(res.max_potential_loss)}</div>
                    <div className="text-[11px] text-[#64748B] mt-1">Loss probability: {res.probability_of_loss}%</div>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 text-xs">
                  <div>
                    <span className="font-semibold text-[#0F172A]">Break-Even:</span>{' '}
                    {res.break_even_units_month ? `${res.break_even_units_month.toLocaleString()} units/month` : 'Contribution ≤ 0'} ·{' '}
                    <span className="font-semibold text-[#0F172A]">Payback Month:</span>{' '}
                    {res.payback_month_median
                      ? `Month ${res.payback_month_median} (${(100 - res.payback_unreached_pct).toFixed(1)}% reach)`
                      : `Not reached within horizon (${res.payback_unreached_pct}% never reach)`}
                  </div>
                </div>

                <div className="text-[11px] text-[#64748B] bg-slate-50 px-3 py-2 rounded-lg border border-slate-200">
                  {res.disclaimer}
                </div>
              </div>

              {/* Risk Assessment + Key Insights */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <div className="vm-card p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold">Risk Assessment</h3>
                    <span className="text-[11px] text-[#64748B]">{scoring?.weight_label}</span>
                  </div>
                  <div className="flex items-center gap-5">
                    <div className="relative w-24 h-24 shrink-0">
                      <svg viewBox="0 0 100 100" className="w-24 h-24 -rotate-90">
                        <circle cx="50" cy="50" r="40" fill="none" stroke="#E2E8F0" strokeWidth="10" />
                        <circle
                          cx="50"
                          cy="50"
                          r="40"
                          fill="none"
                          stroke={gaugeColor}
                          strokeWidth="10"
                          strokeDasharray={`${(gaugePct / 100) * 251.2} 251.2`}
                          strokeLinecap="round"
                        />
                      </svg>
                      <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <span className="text-lg font-bold">{gaugePct}%</span>
                        <span className="text-[10px] text-[#64748B]">Risk</span>
                      </div>
                    </div>
                    <div>
                      <div className="text-base font-bold" style={{ color: gaugeColor }}>
                        {scoring?.risk_classification || '—'} Risk
                      </div>
                      <div className="text-xs text-[#64748B]">
                        Viability Score: <strong className="text-[#0F172A]">{sim?.viability} / 100</strong>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2 pt-2 border-t border-slate-100">
                    {(scoring?.risk_indicators || []).map((ind) => (
                      <div key={ind.key} className="flex items-start gap-2.5 text-xs">
                        <span
                          className={`w-2.5 h-2.5 rounded-full mt-1 shrink-0 ${
                            ind.color === 'green'
                              ? 'bg-[#16A34A]'
                              : ind.color === 'yellow'
                              ? 'bg-[#EAB308]'
                              : 'bg-[#DC2626]'
                          }`}
                        />
                        <div className="flex-1">
                          <div className="flex justify-between font-medium">
                            <span>{ind.label}</span>
                            <span className="text-[#64748B]">{ind.status}</span>
                          </div>
                          <div className="text-[11px] text-[#64748B]">{ind.detail}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Key Insights */}
                <div className="vm-card p-5 space-y-3">
                  <h3 className="text-sm font-semibold">Key Simulation Insights & Bottlenecks</h3>
                  <div className="space-y-2.5">
                    {(res.insights || []).map((ins, i) => (
                      <div key={i} className="p-3 rounded-xl bg-[#F5F8FD] border border-[#DBE7F5] flex gap-2.5">
                        <AlertCircle
                          className={`w-4 h-4 mt-0.5 shrink-0 ${
                            ins.type === 'positive'
                              ? 'text-[#16A34A]'
                              : ins.type === 'risk'
                              ? 'text-[#DC2626]'
                              : ins.type === 'warning'
                              ? 'text-[#F97316]'
                              : 'text-[#2563EB]'
                          }`}
                        />
                        <div>
                          <div className="text-xs font-semibold text-[#0F172A]">{ins.title}</div>
                          <div className="text-xs text-[#64748B]">{ins.text}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Scenario Comparison + Sensitivity Tornado */}
              <div className="vm-card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-semibold mr-2">Scenario Comparison</h3>
                    {(['revenue', 'profit', 'risk'] as const).map((t) => (
                      <button
                        key={t}
                        type="button"
                        onClick={() => setScenarioTab(t)}
                        className={`px-3 py-1 rounded-lg text-xs font-medium capitalize ${
                          scenarioTab === t ? 'bg-[#2563EB] text-white' : 'bg-[#F5F8FD] text-[#64748B]'
                        }`}
                      >
                        {t}
                      </button>
                    ))}
                  </div>
                  <button
                    type="button"
                    onClick={() => navigate('/reports')}
                    className="px-3.5 py-1.5 rounded-xl border border-[#DBE7F5] text-xs font-semibold text-[#0F172A] hover:bg-[#F5F8FD] flex items-center gap-1.5"
                  >
                    <Download className="w-3.5 h-3.5" /> Export Report
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  {(['best', 'expected', 'worst'] as const).map((sc) => {
                    const item = res.scenarios[sc];
                    return (
                      <div key={sc} className="p-4 rounded-xl border border-[#DBE7F5] bg-[#F5F8FD]">
                        <div className="font-semibold uppercase tracking-wider text-[11px] text-[#64748B]">
                          {sc === 'best' ? 'Best Case (P90)' : sc === 'expected' ? 'Expected (P50)' : 'Worst Case (P10)'}
                        </div>
                        <div className="text-lg font-bold mt-1 text-[#0F172A]">
                          {scenarioTab === 'revenue'
                            ? formatINR(item.revenue)
                            : scenarioTab === 'profit'
                            ? formatINR(item.profit)
                            : item.risk_label}
                        </div>
                        <div className="text-[11px] text-[#64748B] mt-1">
                          Closing Cash: {formatINRCompact(item.closing_cash)}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Sensitivity Tornado */}
                {res.sensitivity && res.sensitivity.length > 0 && (
                  <div className="pt-4 border-t border-slate-100">
                    <h4 className="text-xs font-semibold text-[#0F172A] mb-2">
                      Profit Sensitivity Analysis (±10% One-at-a-Time)
                    </h4>
                    <div className="h-52 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={res.sensitivity} layout="vertical" margin={{ left: 30, right: 20 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                          <XAxis type="number" tickFormatter={(v) => formatINRCompact(v)} tick={{ fontSize: 10 }} />
                          <YAxis type="category" dataKey="factor" tick={{ fontSize: 11 }} width={130} />
                          <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                          <Legend />
                          <Bar dataKey="delta_low" name="-10% Impact" fill="#F97316" radius={[4, 4, 4, 4]} />
                          <Bar dataKey="delta_high" name="+10% Impact" fill="#2563EB" radius={[4, 4, 4, 4]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

const SliderField: React.FC<{
  label: string;
  value: number;
  min: number;
  max: number;
  unit: string;
  onChange: (v: number) => void;
}> = ({ label, value, min, max, unit, onChange }) => (
  <div>
    <div className="flex items-center justify-between text-xs mb-1">
      <label className="font-medium text-[#0F172A]">{label}</label>
      <span className="font-semibold text-[#2563EB]">
        {value}
        {unit}
      </span>
    </div>
    <input
      type="range"
      min={min}
      max={max}
      value={value}
      onChange={(e) => onChange(Number(e.target.value))}
      className="w-full accent-[#2563EB]"
    />
  </div>
);
