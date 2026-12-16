'use client';

import { useState } from 'react';
import { login } from '@/lib/api';
import { AuthUser } from '@/lib/types';

interface LoginFormProps {
  onSuccess: (user: AuthUser) => void;
}

export default function LoginForm({ onSuccess }: LoginFormProps) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password) {
      setError('Introduceți utilizatorul și parola');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await login(username.trim(), password);
      onSuccess(res.user);
    } catch (err: any) {
      setError(err?.message || 'Autentificare eșuată');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: '80vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '16px'
    }}>
      <div className="card" style={{ maxWidth: 420, width: '100%', padding: '28px 24px' }}>
        <div style={{ textAlign: 'center', marginBottom: 20 }}>
          <h2 style={{ margin: '0 0 6px', fontSize: 20, fontWeight: 600 }}>InboxDesk</h2>
          <p className="muted small" style={{ margin: 0 }}>Autentificare în panoul de statistici</p>
        </div>

        {error && (
          <div className="notice" style={{ color: 'var(--crit)', borderColor: 'var(--crit-line)', background: 'var(--crit-bg)', marginBottom: 14 }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 14 }}>
            <label className="small muted" style={{ display: 'block', marginBottom: 4, fontWeight: 500 }}>
              Utilizator
            </label>
            <input
              type="text"
              autoFocus
              value={username}
              onChange={e => setUsername(e.target.value)}
              placeholder="utilizator"
              style={{ width: '100%', padding: '8px 12px' }}
              disabled={loading}
            />
          </div>

          <div style={{ marginBottom: 20 }}>
            <label className="small muted" style={{ display: 'block', marginBottom: 4, fontWeight: 500 }}>
              Parolă
            </label>
            <input
              type="password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="••••••••••••"
              style={{ width: '100%', padding: '8px 12px' }}
              disabled={loading}
            />
          </div>

          <button
            type="submit"
            className="btn primary"
            style={{ width: '100%', justifyContent: 'center', padding: '10px 16px', fontSize: 14 }}
            disabled={loading}
            aria-busy={loading}
          >
            {loading ? 'Se verifică...' : 'Conectare'}
          </button>
        </form>
      </div>
    </div>
  );
}
