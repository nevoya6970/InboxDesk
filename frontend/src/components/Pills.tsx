import React from 'react';

export function Pill({ variant, children }: { variant: 'crit' | 'warn' | 'ok' | 'info' | 'mute'; children: React.ReactNode }) {
  return <span className={`pill ${variant}`}>{children}</span>;
}

export function Chip({ variant, children }: { variant?: 'crit' | 'ok' | 'exc'; children: React.ReactNode }) {
  return <span className={`chip ${variant || ''}`}>{children}</span>;
}
