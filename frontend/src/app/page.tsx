'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import Header from '@/components/Header';
import TabBar from '@/components/TabBar';
import Filters from '@/components/Filters';
import SummaryTab from '@/components/SummaryTab';
import ReportsTab from '@/components/ReportsTab';
import ConfigPanel from '@/components/ConfigPanel';
import LoginForm from '@/components/LoginForm';
import {
  fetchMonths,
  fetchCategories,
  fetchLastRun,
  fetchDashboard,
  fetchMailStatus,
  syncMailbox,
  fetchMe,
  logout,
  getAuthToken,
} from '@/lib/api';
import { Month, Category, LastRun, MailStatus, AuthUser } from '@/lib/types';

const EMPTY_RUN: LastRun = { at: null, new: 0, duplicate: 0, unclassified: 0, errors: [], per_type: {} };

export default function Dashboard() {
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);

  const [activeTab, setActiveTab] = useState('sumar');
  const [months, setMonths] = useState<Month[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [month, setMonth] = useState('');

  const [lastRun, setLastRun] = useState<LastRun | null>(null);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  const [showConfig, setShowConfig] = useState(false);

  // Check authentication on initial load
  useEffect(() => {
    const token = getAuthToken();
    if (token) {
      fetchMe()
        .then(user => setAuthUser(user))
        .catch(() => {
          logout();
          setAuthUser(null);
        })
        .finally(() => setCheckingAuth(false));
    } else {
      setCheckingAuth(false);
    }
  }, []);

  const loadMonths = useCallback(async () => {
    const ms = await fetchMonths().catch(() => [] as Month[]);
    const withAll = [{ id: 'toate', label: 'Toate lunile' }, ...ms];
    setMonths(withAll);
    setMonth(prev => (prev && withAll.some(m => m.id === prev) ? prev : 'toate'));
  }, []);

  const loadConfig = useCallback(() => {
    fetchCategories().then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    if (!authUser) return;
    loadMonths();
    loadConfig();
    fetchLastRun().then(setLastRun).catch(() => setLastRun(EMPTY_RUN));
  }, [authUser, loadMonths, loadConfig]);

  useEffect(() => {
    if (!authUser || !month) { setData(null); return; }
    setLoading(true);
    fetchDashboard(activeTab, month, '', '')
      .then(d => setData(d))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, [authUser, activeTab, month, refreshKey]);

  const handleRefresh = () => {
    setRefreshKey(k => k + 1);
    loadMonths();
    fetchLastRun().then(setLastRun).catch(() => {});
  };

  // --- Mailbox sync ---
  const [mail, setMail] = useState<MailStatus | null>(null);
  const [syncing, setSyncing] = useState(false);
  const lastMailAt = useRef<string | null>(null);

  const loadMail = useCallback(async () => {
    if (!authUser) return;
    const st = await fetchMailStatus().catch(() => null);
    if (!st) return;
    setMail(st);
    const at = st.last?.at ?? null;
    if (lastMailAt.current !== null && at && at !== lastMailAt.current && (st.last?.new ?? 0) > 0) {
      setRefreshKey(k => k + 1);
      loadMonths();
      fetchLastRun().then(setLastRun).catch(() => {});
    }
    lastMailAt.current = at ?? '';
  }, [authUser, loadMonths]);

  useEffect(() => {
    if (!authUser) return;
    loadMail();
    const t = setInterval(loadMail, 60000);
    return () => clearInterval(t);
  }, [authUser, loadMail]);

  const handleMailSync = async () => {
    setSyncing(true);
    try {
      await syncMailbox();
    } catch (e) {
      console.error(e);
    } finally {
      setSyncing(false);
      await loadMail();
      handleRefresh();
    }
  };

  const handleLogout = () => {
    logout();
    setAuthUser(null);
    setData(null);
  };

  if (checkingAuth) {
    return (
      <div style={{ minHeight: '60vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <p className="muted">Se verifică autentificarea...</p>
      </div>
    );
  }

  if (!authUser) {
    return <LoginForm onSuccess={user => setAuthUser(user)} />;
  }

  const isAdmin = authUser.role === 'admin';

  return (
    <div className="wrap">
      <Header
        user={authUser}
        lastRun={lastRun}
        onConfig={() => setShowConfig(true)}
        onRefresh={handleRefresh}
        loading={loading}
        mail={mail}
        syncing={syncing}
        onMailSync={handleMailSync}
        onLogout={handleLogout}
      />

      {lastRun?.errors && lastRun.errors.length > 0 && (
        <div className="notice">
          <strong>Atenție:</strong> Au apărut erori la ultima rulare: {lastRun.errors.join(', ')}
        </div>
      )}

      {months.length === 0 ? (
        <div className="notice">
          Nu există e-mailuri importate încă. Sincronizarea automată verifică căsuța poștală la fiecare 5 minute.
        </div>
      ) : (
        <>
          <div className="bar-filters">
            <TabBar activeTab={activeTab} onTabChange={setActiveTab} />
            <Filters
              months={months}
              month={month}
              onMonthChange={setMonth}
            />
          </div>

          <main aria-live="polite">
            {activeTab === 'sumar' && <SummaryTab data={data} />}
            {activeTab === 'reports' && (
              <ReportsTab
                data={data}
                categories={categories}
                onChanged={handleRefresh}
                isAdmin={isAdmin}
              />
            )}
          </main>
        </>
      )}

      <footer className="small muted" style={{ marginTop: 24, textAlign: 'center' }}>
        InboxDesk &middot; statistici help desk
      </footer>

      {showConfig && isAdmin && (
        <ConfigPanel
          categories={categories}
          onClose={() => setShowConfig(false)}
          onUpdate={loadConfig}
          onDataChanged={handleRefresh}
        />
      )}
    </div>
  );
}
