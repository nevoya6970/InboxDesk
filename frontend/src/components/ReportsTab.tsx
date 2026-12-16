'use client';

import { useState, useMemo } from 'react';
import { DashboardReports, Category } from '@/lib/types';
import { Chip } from './Pills';
import { setEmailCategory, reclassifyEmails, setEmailAssignee } from '@/lib/api';

interface ReportsTabProps {
  data: DashboardReports | null;
  categories: Category[];
  onChanged: () => void;
  isAdmin?: boolean;
}

export default function ReportsTab({ data, categories, onChanged, isAdmin = false }: ReportsTabProps) {
  const [filterCat, setFilterCat] = useState<string>('');
  const [msg, setMsg] = useState('');

  const filtered = useMemo(() => {
    if (!data?.reports) return [];
    if (!filterCat) return data.reports;
    if (filterCat === 'none') return data.reports.filter(r => r.category_id == null);
    return data.reports.filter(r => String(r.category_id) === filterCat);
  }, [data, filterCat]);

  const assignees = useMemo(() => {
    if (!data?.reports) return [];
    const set = new Set<string>();
    data.reports.forEach(r => r.assignee && set.add(r.assignee));
    return Array.from(set).sort();
  }, [data]);

  if (!data || !data.reports) return <div className="empty">Se încarcă...</div>;

  const uncategorized = data.reports.filter(r => r.category_id == null).length;

  const assignCat = async (emailId: number, value: string) => {
    try {
      await setEmailCategory(emailId, value ? Number(value) : null);
      setMsg('');
      onChanged();
    } catch (e: any) { setMsg(e.message || 'Eroare la salvare'); }
  };

  const assignTech = async (emailId: number, value: string) => {
    try {
      await setEmailAssignee(emailId, value || null);
      setMsg('');
      onChanged();
    } catch (e: any) { setMsg(e.message || 'Eroare la salvare'); }
  };

  const reclassify = async () => {
    try {
      const r = await reclassifyEmails();
      setMsg(`${r.updated} e-mailuri au fost categorisite automat.`);
      onChanged();
    } catch (e: any) { setMsg(e.message || 'Eroare'); }
  };

  return (
    <div className="card">
      <datalist id="assignee-list">
        {assignees.map(a => <option key={a} value={a} />)}
      </datalist>
      <div className="card-h">
        <h3>E-mailuri importate ({filtered.length})</h3>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {isAdmin && uncategorized > 0 && (
            <button className="btn" onClick={reclassify} title="Reaplică cuvintele cheie">
              Re-categorisește automat
            </button>
          )}
          <select value={filterCat} onChange={e => setFilterCat(e.target.value)}>
            <option value="">Toate categoriile</option>
            {categories.map(c => <option key={c.id} value={String(c.id)}>{c.name}</option>)}
            <option value="none">Necategorizat ({uncategorized})</option>
          </select>
        </div>
      </div>

      {msg && <div className="notice">{msg}</div>}

      <div className="tbl-wrap">
        <table className="tbl">
          <thead>
            <tr>
              <th>Dată</th>
              <th>Expeditor</th>
              <th>Subiect</th>
              <th>Categorie</th>
              <th>Responsabil (IT)</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map(r => (
              <tr key={r.id}>
                <td style={{ whiteSpace: 'nowrap' }}>
                  {r.received_date ? new Date(r.received_date).toLocaleString('ro-RO', { dateStyle: 'short', timeStyle: 'short' }) : '-'}
                </td>
                <td>{r.sender}</td>
                <td>{r.subject}</td>
                <td>
                  {isAdmin ? (
                    <select
                      value={r.category_id == null ? '' : String(r.category_id)}
                      onChange={e => assignCat(r.id, e.target.value)}
                      style={r.category_id == null ? { borderColor: 'var(--warn-line)', background: 'var(--warn-bg)' } : undefined}
                    >
                      <option value="">— Necategorizat —</option>
                      {categories.map(c => <option key={c.id} value={String(c.id)}>{c.name}</option>)}
                    </select>
                  ) : (
                    <span>{r.category_name || <span className="muted">— Necategorizat —</span>}</span>
                  )}
                </td>
                <td>
                  {isAdmin ? (
                    <input 
                      type="text" 
                      list="assignee-list"
                      defaultValue={r.assignee || ''} 
                      placeholder="— Nespecificat —"
                      onBlur={e => { if (e.target.value !== (r.assignee || '')) assignTech(r.id, e.target.value); }}
                      onKeyDown={e => { if (e.key === 'Enter') e.currentTarget.blur(); }}
                      style={{ width: 140, padding: '4px 8px' }}
                    />
                  ) : (
                    <span>{r.assignee || <span className="muted">-</span>}</span>
                  )}
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr><td colSpan={5} className="empty" style={{ textAlign: 'center' }}>Nu există e-mailuri.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
