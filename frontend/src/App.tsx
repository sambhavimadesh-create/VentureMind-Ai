import React, { useCallback, useEffect, useRef, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { apiRequest } from './api/client';
import { Layout } from './components/Layout';
import { AlertsPage } from './pages/AlertsPage';
import { CompanySetupPage } from './pages/CompanySetupPage';
import { DashboardPage } from './pages/DashboardPage';
import { EntryFormPage } from './pages/EntryFormPage';
import { ReportsPage } from './pages/ReportsPage';
import { SettingsRuleBookPage } from './pages/SettingsRuleBookPage';
import { SimulationCentrePage } from './pages/SimulationCentrePage';
import { AlertItem, BusinessEntry, Company, SimulationRecord } from './types';

function MasterApp() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [activeCompanyId, setActiveCompanyId] = useState<number | null>(() => {
    const saved = localStorage.getItem('vm_active_company_id');
    return saved ? Number(saved) : null;
  });
  const [latestEntry, setLatestEntry] = useState<BusinessEntry | null>(null);
  const [latestSim, setLatestSim] = useState<SimulationRecord | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [lastSync, setLastSync] = useState<Date>(new Date());
  const [toastAlert, setToastAlert] = useState<AlertItem | null>(null);

  const seenAlertIdsRef = useRef<Set<number>>(new Set());
  const initializedAlertsRef = useRef<boolean>(false);

  const loadCompanies = useCallback(async () => {
    const list = await apiRequest<Company[]>('/companies');
    setCompanies(list);
    if (list.length > 0) {
      setActiveCompanyId((prev) => {
        if (prev && list.some((c) => c.id === prev)) return prev;
        return list[0].id;
      });
    }
  }, []);

  const loadCompanyContext = useCallback(async (companyId: number, checkToast = false) => {
    const [entries, sim, alertList] = await Promise.all([
      apiRequest<BusinessEntry[]>(`/entries?company_id=${companyId}&limit=1`),
      apiRequest<SimulationRecord | null>(`/companies/${companyId}/simulations/latest`),
      apiRequest<AlertItem[]>(`/alerts?company_id=${companyId}`),
    ]);
    setLatestEntry(entries[0] || null);
    setLatestSim(sim);
    setAlerts(alertList);
    setLastSync(new Date());

    if (checkToast && initializedAlertsRef.current) {
      const brandNew = alertList.find(
        (a) => a.status === 'new' && !seenAlertIdsRef.current.has(a.id)
      );
      if (brandNew) {
        setToastAlert(brandNew);
      }
    }
    alertList.forEach((a) => seenAlertIdsRef.current.add(a.id));
    initializedAlertsRef.current = true;
  }, []);

  useEffect(() => {
    loadCompanies();
  }, [loadCompanies]);

  useEffect(() => {
    if (!activeCompanyId) return;
    localStorage.setItem('vm_active_company_id', String(activeCompanyId));
    initializedAlertsRef.current = false;
    seenAlertIdsRef.current = new Set();
    setToastAlert(null);
    loadCompanyContext(activeCompanyId, false);
  }, [activeCompanyId, loadCompanyContext]);

  // 3-second live polling (Section 2 & 10.2)
  useEffect(() => {
    if (!activeCompanyId) return;
    const timer = setInterval(() => {
      loadCompanies();
      loadCompanyContext(activeCompanyId, true);
    }, 3000);
    return () => clearInterval(timer);
  }, [activeCompanyId, loadCompanies, loadCompanyContext]);

  const activeCompany = companies.find((c) => c.id === activeCompanyId) || null;

  return (
    <Layout
      companies={companies}
      activeCompany={activeCompany}
      onSelectCompany={(id) => setActiveCompanyId(id)}
      onCompanyCreated={(c) => {
        setCompanies((prev) => [...prev, c]);
        setActiveCompanyId(c.id);
      }}
      alerts={alerts}
      lastSync={lastSync}
      toastAlert={toastAlert}
      onDismissToast={() => setToastAlert(null)}
    >
      <Routes>
        <Route
          path="/"
          element={
            <DashboardPage
              company={activeCompany}
              latestEntry={latestEntry}
              latestSim={latestSim}
              alerts={alerts}
            />
          }
        />
        <Route
          path="/setup"
          element={
            <CompanySetupPage
              company={activeCompany}
              onUpdated={() => {
                loadCompanies();
                if (activeCompanyId) loadCompanyContext(activeCompanyId, false);
              }}
            />
          }
        />
        <Route
          path="/simulation"
          element={
            <SimulationCentrePage
              company={activeCompany}
              latestSim={latestSim}
              onSimCompleted={(s) => {
                setLatestSim(s);
                loadCompanies();
              }}
            />
          }
        />
        <Route
          path="/alerts"
          element={
            <AlertsPage
              company={activeCompany}
              alerts={alerts}
              onRefresh={() => activeCompanyId && loadCompanyContext(activeCompanyId, false)}
            />
          }
        />
        <Route
          path="/reports"
          element={
            <ReportsPage
              company={activeCompany}
              latestEntry={latestEntry}
              latestSim={latestSim}
              alerts={alerts}
            />
          }
        />
        <Route path="/settings" element={<SettingsRuleBookPage company={activeCompany} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Standalone Entry Form for Laptop A — no Master Dashboard chrome */}
        <Route path="/entry" element={<EntryFormPage />} />
        <Route path="/*" element={<MasterApp />} />
      </Routes>
    </BrowserRouter>
  );
}
