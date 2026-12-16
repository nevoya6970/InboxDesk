'use client';

import { useState } from 'react';
import { Category } from '@/lib/types';
import {
  addCategory,
  updateCategory,
  deleteCategory,
  deleteAllEmails,
} from '@/lib/api';

function CategoryRow({
  cat,
  onSave,
  onDelete,
}: {
  cat: Category;
  onSave: (id: number, name: string, keywords: string) => void;
  onDelete: (id: number) => void;
}) {
  const [name, setName] = useState(cat.name);
  const [keywords, setKeywords] = useState(cat.keywords);
  const dirty = name !== cat.name || keywords !== cat.keywords;

  return (
    <div className="config-row">
      <input value={name} onChange={e => setName(e.target.value)} style={{ maxWidth: 170 }} />
      <input
        value={keywords}
        onChange={e => setKeywords(e.target.value)}
        placeholder="cuvinte cheie, separate prin virgulă"
      />
      {dirty && (
        <button className="btn primary" onClick={() => onSave(cat.id, name, keywords)}>
          Salvează
        </button>
      )}
      <button className="del" onClick={() => onDelete(cat.id)} title="Șterge">
        ✕
      </button>
    </div>
  );
}

export default function ConfigPanel({
  categories,
  onClose,
  onUpdate,
  onDataChanged,
}: {
  categories: Category[];
  onClose: () => void;
  onUpdate: () => void;
  onDataChanged?: () => void;
}) {
  const [newCatName, setNewCatName] = useState('');
  const [newCatKeywords, setNewCatKeywords] = useState('');
  const [error, setError] = useState('');

  const run = async (fn: () => Promise<unknown>) => {
    try {
      setError('');
      await fn();
      onUpdate();
    } catch (e: any) {
      setError(e?.message || 'A apărut o eroare');
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" style={{ maxWidth: 760 }} onClick={e => e.stopPropagation()}>
        <h2>Configurare</h2>

        {error && (
          <div
            className="notice"
            style={{ color: 'var(--crit)', borderColor: 'var(--crit-line)', background: 'var(--crit-bg)' }}
          >
            {error}
          </div>
        )}

        <h3>Categorii</h3>
        <p className="muted small">
          E-mailurile sunt categorisite automat după cuvintele cheie (prima categorie care se potrivește câștigă;
          diacriticele sunt ignorate). Cele care nu se potrivesc rămân necategorizate și le poți seta manual în tab-ul
          Rapoarte.
        </p>
        {categories.map(c => (
          <CategoryRow
            key={`${c.id}-${c.name}-${c.keywords}`}
            cat={c}
            onSave={(id, n, k) => run(() => updateCategory(id, n, k))}
            onDelete={id => run(() => deleteCategory(id))}
          />
        ))}
        <div className="config-row">
          <input
            placeholder="Nume (ex: Hardware support)"
            value={newCatName}
            onChange={e => setNewCatName(e.target.value)}
            style={{ maxWidth: 170 }}
          />
          <input
            placeholder="Cuvinte cheie (ex: imprimanta, monitor)"
            value={newCatKeywords}
            onChange={e => setNewCatKeywords(e.target.value)}
          />
          <button
            className="btn"
            onClick={() => {
              if (!newCatName.trim()) {
                setError('Numele categoriei este obligatoriu');
                return;
              }
              run(async () => {
                await addCategory(newCatName.trim(), newCatKeywords);
                setNewCatName('');
                setNewCatKeywords('');
              });
            }}
          >
            Adaugă
          </button>
        </div>

        <h3 style={{ marginTop: 24 }}>Date importate</h3>
        <p className="muted small">
          Șterge toate e-mailurile importate și resetează cursorul căsuței poștale pentru a re-citi e-mailurile de la zero.
        </p>
        <button
          className="btn"
          style={{ color: 'var(--crit)', borderColor: 'var(--crit-line)' }}
          onClick={() => {
            if (!window.confirm('Sigur ștergi TOATE e-mailurile importate? Sincronizarea va re-citi căsuța poștală.'))
              return;
            run(async () => {
              await deleteAllEmails();
              onDataChanged?.();
            });
          }}
        >
          🗑 Șterge toate e-mailurile
        </button>

        <div className="modal-actions" style={{ marginTop: 20 }}>
          <button className="btn primary" onClick={onClose}>
            Închide
          </button>
        </div>
      </div>
    </div>
  );
}
