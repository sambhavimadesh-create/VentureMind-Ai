import React, { useMemo, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Bell,
  Building2,
  ChevronDown,
  FileBarChart2,
  LayoutDashboard,
  Lock,
  Plus,
  Search,
  Settings,
  TrendingUp,
  X,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { AlertItem, Company } from '../types';

interface LayoutProps {
  companies: Company[];
  activeCompany: Company | null;
  onSelectCompany: (id: number) => void;
  onCompanyCreated: (c: Company) => void;
  alerts: AlertItem[];
  lastSync: Date;
  toastAlert: AlertItem | null;
  onDismissToast: () => void;
  children: React.ReactNode;
}

const INDUSTRIES = ['Food & Beverage', 'Retail', 'Manufacturing', 'E-commerce', 'Services', 'Other'];

export const Layout: React.FC<LayoutProps> = ({
  companies,
  activeCompany,
  onSelectCompany,
  onCompanyCreated,
  alerts,
  lastSync,
  toastAlert,
  onDismissToast,
  children,
}) => {
  const location = useLocation();
  const navigate = useNavigate();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newName, setNewName] = useState('');
  const [newIndustry, setNewIndustry] = useState('Food & Beverage');
  const [newLocation, setNewLocation] = useState('Bengaluru, Karnataka');
  const [newState, setNewState] = useState<'pre_launch' | 'launched'>('pre_launch');
  const [creating, setCreating] = useState(false);
  const [createErr, setCreateErr] = useState('');

  const unreadCount = useMemo(() => alerts.filter((a) => a.status === 'new').length, [alerts]);

  const filteredCompanies = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return companies;
    return companies.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        (c.industry || '').toLowerCase().includes(q) ||
        (c.team_code || '').toLowerCase().includes(q)
    );
  }, [companies, searchTerm]);

  const handleCreateCompany = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) {
      setCreateErr('Company name is required.');
      return;
    }
    setCreating(true);
    setCreateErr('');
    try {
      const created = await apiRequest<Company>('/companies', {
        method: 'POST',
        body: JSON.stringify({
          name: newName.trim(),
          industry: newIndustry,
          location: newLocation.trim() || 'India',
          company_state: newState,
        }),
      });
      onCompanyCreated(created);
      setShowCreateModal(false);
      setNewName('');
      setDropdownOpen(false);
    } catch (err: any) {
      setCreateErr(err.message || 'Could not create company.');
    } finally {
      setCreating(false);
    }
  };

  const navItems = [
    { path: '/', label: 'Dashboard', icon: LayoutDashboard },
    { path: '/setup', label: 'Company Setup', icon: Building2 },
    { path: '/simulation', label: 'Simulation Centre', icon: TrendingUp },
    { path: '/alerts', label: 'Alerts', icon: AlertTriangle, badge: unreadCount },
    { path: '/reports', label: 'Reports', icon: FileBarChart2 },
    { path: '/settings', label: 'Settings & Rule Book', icon: Settings },
  ];

  const comingSoonItems = [
    'Competitor Analysis',
    'Financial Analysis',
    'Risk Analysis',
    'Market Research',
  ];

  return (
    <div className="min-h-screen flex bg-[#F5F8FD] text-[#0F172A]">
      {/* Sidebar */}
      <aside className="no-print w-64 bg-[#0B1F3A] text-white flex flex-col shrink-0">
        <div className="px-5 py-5 border-b border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#2563EB] flex items-center justify-center font-bold text-white shadow-sm">
              VM
            </div>
            <div>
              <div className="font-semibold text-sm tracking-tight">VentureMind AI</div>
              <div className="text-[11px] text-slate-300">Startup Intelligence Platform</div>
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active =
              item.path === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  active
                    ? 'bg-[#2563EB] text-white'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                </span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="px-2 py-0.5 text-[11px] font-semibold rounded-full bg-[#DC2626] text-white">
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}

          <div className="pt-5 pb-1 px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            Future Modules
          </div>
          {comingSoonItems.map((label) => (
            <div
              key={label}
              aria-disabled="true"
              className="flex items-center justify-between px-3 py-2 rounded-xl text-xs text-slate-400/70 cursor-not-allowed select-none"
            >
              <span className="flex items-center gap-2.5">
                <Lock className="w-3.5 h-3.5" />
                <span>{label}</span>
              </span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/10 text-slate-300">
                Soon
              </span>
            </div>
          ))}
        </nav>

        <div className="p-4 border-t border-white/10 text-xs text-slate-300 space-y-1">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#16A34A] animate-pulse" />
            <span>Live Polling (3s)</span>
          </div>
          <div className="text-[11px] text-slate-400">
            Last sync: {lastSync.toLocaleTimeString()}
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="no-print h-16 bg-white border-b border-[#DBE7F5] px-6 flex items-center justify-between gap-4 sticky top-0 z-20">
          {/* Searchable Company Selector */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setDropdownOpen((o) => !o)}
              className="flex items-center gap-3 px-3.5 py-2 rounded-xl border border-[#DBE7F5] bg-[#F5F8FD] hover:bg-white transition-colors min-w-[260px] justify-between"
            >
              <div className="flex items-center gap-2.5 text-left">
                <Building2 className="w-4 h-4 text-[#2563EB]" />
                <div>
                  <div className="text-sm font-semibold text-[#0F172A] leading-tight">
                    {activeCompany ? activeCompany.name : 'Select Company'}
                  </div>
                  <div className="text-[11px] text-[#64748B]">
                    {activeCompany
                      ? `${activeCompany.industry || 'General'} · ${
                          activeCompany.company_state === 'launched' ? 'Launched' : 'Pre-launch'
                        }`
                      : 'No company selected'}
                  </div>
                </div>
              </div>
              <ChevronDown className="w-4 h-4 text-[#64748B]" />
            </button>

            {dropdownOpen && (
              <div className="absolute left-0 mt-2 w-80 bg-white border border-[#DBE7F5] rounded-2xl shadow-xl p-2 z-30">
                <div className="flex items-center gap-2 px-2.5 py-1.5 border border-[#DBE7F5] rounded-xl bg-[#F5F8FD] mb-2">
                  <Search className="w-3.5 h-3.5 text-[#64748B]" />
                  <input
                    type="text"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    placeholder="Search companies or teams..."
                    className="w-full bg-transparent text-xs outline-none"
                  />
                </div>
                <div className="max-h-60 overflow-y-auto space-y-1">
                  {filteredCompanies.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => {
                        onSelectCompany(c.id);
                        setDropdownOpen(false);
                      }}
                      className={`w-full text-left px-3 py-2 rounded-xl text-xs flex items-center justify-between transition-colors ${
                        activeCompany?.id === c.id
                          ? 'bg-[#2563EB]/10 text-[#2563EB] font-semibold'
                          : 'hover:bg-slate-50 text-[#0F172A]'
                      }`}
                    >
                      <div>
                        <div className="font-medium">{c.name}</div>
                        <div className="text-[11px] text-[#64748B]">
                          {c.industry || 'General'} {c.team_code ? `· ${c.team_code}` : ''}
                        </div>
                      </div>
                      <span className="text-[11px] text-[#64748B]">{c.setup_progress_pct}%</span>
                    </button>
                  ))}
                  {filteredCompanies.length === 0 && (
                    <div className="text-xs text-[#64748B] px-3 py-2">No matching companies.</div>
                  )}
                </div>
                <div className="border-t border-[#DBE7F5] mt-2 pt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => setShowCreateModal(true)}
                    className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-[#2563EB] text-white text-xs font-medium hover:bg-blue-700"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    New Company
                  </button>
                  {activeCompany && (
                    <button
                      type="button"
                      onClick={() => {
                        setDropdownOpen(false);
                        navigate('/setup');
                      }}
                      className="px-3 py-2 rounded-xl border border-[#DBE7F5] text-xs font-medium hover:bg-slate-50"
                    >
                      Edit Details
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Right Header Controls */}
          <div className="flex items-center gap-4">
            <div className="hidden md:flex items-center gap-2 text-xs text-[#64748B] bg-[#F5F8FD] px-3 py-1.5 rounded-full border border-[#DBE7F5]">
              <Activity className="w-3.5 h-3.5 text-[#16A34A]" />
              <span>Live</span>
            </div>

            <button
              type="button"
              onClick={() => navigate('/alerts')}
              className="relative p-2 rounded-xl border border-[#DBE7F5] hover:bg-[#F5F8FD] transition-colors"
              title="View Alerts"
            >
              <Bell className="w-4 h-4 text-[#0F172A]" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#DC2626] text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>

            <div className="w-8 h-8 rounded-full bg-[#0B1F3A] text-white text-xs font-semibold flex items-center justify-center">
              FD
            </div>
          </div>
        </header>

        {/* Live New Alert Toast */}
        {toastAlert && (
          <div className="no-print mx-6 mt-4 p-3.5 rounded-xl bg-white border-l-4 border-[#DC2626] shadow-md flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <AlertTriangle className="w-5 h-5 text-[#DC2626] shrink-0" />
              <div>
                <div className="text-sm font-semibold text-[#0F172A]">
                  New Live Alert: {toastAlert.title}
                </div>
                <div className="text-xs text-[#64748B]">{toastAlert.message}</div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  onDismissToast();
                  navigate('/alerts');
                }}
                className="px-3 py-1.5 rounded-lg bg-[#2563EB] text-white text-xs font-medium"
              >
                View
              </button>
              <button
                type="button"
                onClick={onDismissToast}
                className="p-1 text-[#64748B] hover:text-[#0F172A]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Main Workspace */}
        <main className="flex-1 p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>

      {/* Create Company Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl border border-[#DBE7F5] shadow-2xl max-w-md w-full p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold">Create New Company</h3>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="p-1 text-[#64748B] hover:text-[#0F172A]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateCompany} className="space-y-4">
              <div>
                <label className="block text-xs font-medium mb-1">
                  Company Name <span className="text-[#DC2626]">*</span>
                </label>
                <input
                  type="text"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g. UrbanRoast Cafe"
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm outline-none focus:border-[#2563EB]"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium mb-1">Industry</label>
                  <select
                    value={newIndustry}
                    onChange={(e) => setNewIndustry(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm bg-white"
                  >
                    {INDUSTRIES.map((ind) => (
                      <option key={ind} value={ind}>
                        {ind}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium mb-1">Company State</label>
                  <select
                    value={newState}
                    onChange={(e) => setNewState(e.target.value as 'pre_launch' | 'launched')}
                    className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm bg-white"
                  >
                    <option value="pre_launch">Pre-launch</option>
                    <option value="launched">Launched</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Location (City, State)</label>
                <input
                  type="text"
                  value={newLocation}
                  onChange={(e) => setNewLocation(e.target.value)}
                  placeholder="e.g. Bengaluru, Karnataka"
                  className="w-full px-3 py-2 rounded-xl border border-[#DBE7F5] text-sm outline-none focus:border-[#2563EB]"
                />
              </div>
              {createErr && <div className="text-xs text-[#DC2626]">{createErr}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 rounded-xl border border-[#DBE7F5] text-sm font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="px-4 py-2 rounded-xl bg-[#2563EB] text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
                >
                  {creating ? 'Creating...' : 'Create Company'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
