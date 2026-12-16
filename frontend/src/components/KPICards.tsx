import { KPI } from '@/lib/types';

export default function KPICards({ kpis }: { kpis: KPI[] }) {
  if (!kpis || kpis.length === 0) return null;
  return (
    <div className="kpis">
      {kpis.map((kpi, idx) => (
        <div key={idx} className={`kpi ${kpi.variant || ''}`}>
          <p className="l">{kpi.label}</p>
          <p className="v num">{typeof kpi.value === 'number' ? kpi.value.toLocaleString('ro-RO') : kpi.value}</p>
          {kpi.sub && <p className="s">{kpi.sub}</p>}
        </div>
      ))}
    </div>
  );
}
