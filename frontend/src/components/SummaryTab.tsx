'use client';

import { DashboardSummary, TopUser } from '@/lib/types';
import KPICards from './KPICards';
import { Pill } from './Pills';

export default function SummaryTab({ data }: { data: DashboardSummary | null }) {
  if (!data || !data.kpis) return <div className="empty">Se încarcă...</div>;

  const total = Number(data.kpis[0]?.value) || 1;

  const renderBreakdown = (title: string, items: Record<string, number>) => {
    return (
      <div className="card" style={{ minWidth: 280 }}>
        <div className="card-h">
          <h3>{title}</h3>
        </div>
        {Object.entries(items).map(([name, count]) => {
          const pct = Math.min(100, (count / total) * 100);
          return (
            <div key={name} className="firm-row">
              <div className="lbl" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                <span>{name}</span>
                <span className="muted small">{count}</span>
              </div>
              <div className="bar ok">
                <i style={{ width: `${pct}%` }}></i>
              </div>
            </div>
          );
        })}
        {Object.keys(items).length === 0 && <div className="empty">Fără date.</div>}
      </div>
    );
  };

  const renderTopUsers = (users: TopUser[] = []) => {
    const maxCount = users.length > 0 ? users[0].count : 1;
    return (
      <div className="card" style={{ minWidth: 280 }}>
        <div className="card-h">
          <h3>Top 10 Utilizatori</h3>
        </div>
        {users.map((u, idx) => {
          const pct = Math.min(100, (u.count / maxCount) * 100);
          return (
            <div key={u.name} className="firm-row">
              <div className="lbl" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  <span className="small muted" style={{ width: 20 }}>#{idx + 1}</span>
                  <span style={{ fontWeight: idx < 3 ? 500 : 400 }}>{u.name}</span>
                </span>
                <Pill variant={idx === 0 ? 'crit' : idx < 3 ? 'warn' : 'info'}>
                  {u.count} {u.count === 1 ? 'e-mail' : 'e-mailuri'}
                </Pill>
              </div>
              <div className="bar">
                <i style={{ width: `${pct}%` }}></i>
              </div>
            </div>
          );
        })}
        {users.length === 0 && <div className="empty">Fără date.</div>}
      </div>
    );
  };

  return (
    <>
      <KPICards kpis={data.kpis} />

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 14 }}>
        {renderTopUsers(data.top_users || [])}
        {renderBreakdown('Pe Categorie', data.by_category || {})}
        {renderBreakdown('Pe Responsabil (IT)', data.by_assignee || {})}
      </div>
    </>
  );
}
