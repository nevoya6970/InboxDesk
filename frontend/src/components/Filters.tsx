'use client';

import { Month } from '@/lib/types';

interface FiltersProps {
  months: Month[];
  month: string;
  onMonthChange: (m: string) => void;
}

export default function Filters({ months, month, onMonthChange }: FiltersProps) {
  return (
    <div className="filters">
      <select value={month} onChange={e => onMonthChange(e.target.value)} style={{ minWidth: 160 }}>
        <option value="">Alege luna...</option>
        {months.map(m => (
          <option key={m.id} value={m.id}>
            {m.label}
          </option>
        ))}
      </select>
    </div>
  );
}
