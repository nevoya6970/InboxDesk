'use client';

import { LastRun, MailStatus, AuthUser } from '@/lib/types';
import { Pill } from './Pills';

interface HeaderProps {
  user: AuthUser;
  lastRun: LastRun | null;
  onConfig: () => void;
  onRefresh: () => void;
  loading: boolean;
  mail: MailStatus | null;
  syncing: boolean;
  onMailSync: () => void;
  onLogout: () => void;
}

function mailLine(mail: MailStatus): string {
  const last = mail.last;
  if (!last) return `Mailbox ${mail.mailbox}: în așteptarea primei sincronizări`;
  const when = last.at ? new Date(last.at).toLocaleString('ro-RO', { dateStyle: 'short', timeStyle: 'short' }) : '';
  if (!last.ok) return `Mailbox: eroare la ${when}`;
  return `Mailbox sincronizat ${when} (${last.new ?? 0} noi)`;
}

export default function Header({
  user,
  lastRun,
  onConfig,
  onRefresh,
  loading,
  mail,
  syncing,
  onMailSync,
  onLogout
}: HeaderProps) {
  const mailError = mail?.configured && mail.last && !mail.last.ok ? mail.last.error : null;
  const isAdmin = user.role === 'admin';

  return (
    <>
      <div className="top">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <h1>InboxDesk</h1>
            <Pill variant={isAdmin ? 'crit' : 'info'}>
              {isAdmin ? 'Admin' : 'Tehnician'}
            </Pill>
          </div>
          {lastRun?.at && <div className="sub">Date generate la {new Date(lastRun.at).toLocaleString('ro-RO')}</div>}
        </div>
        <div className="upd">
          {mail?.configured && <span className="small muted">{mailLine(mail)}</span>}

          {/* Doar Admin poate accesa Config și Verifică mail */}
          {isAdmin && (
            <>
              <button type="button" className="btn" onClick={onConfig}>
                ⚙️ Config
              </button>
              {mail?.configured && (
                <button type="button" className="btn" onClick={onMailSync} aria-busy={syncing} disabled={syncing}>
                  📬 {syncing ? 'Se verifică...' : 'Verifică mail'}
                </button>
              )}
            </>
          )}

          <button type="button" className="btn primary" onClick={onRefresh} aria-busy={loading}>
            🔄 Actualizează
          </button>

          <button type="button" className="btn" onClick={onLogout} title="Ieșire din cont" style={{ color: 'var(--ink-2)' }}>
            🚪 Ieșire
          </button>
        </div>
      </div>
      {mailError && (
        <div className="notice" style={{ color: 'var(--crit)', borderColor: 'var(--crit-line)', background: 'var(--crit-bg)' }}>
          <strong>Sincronizare mailbox eșuată:</strong> {mailError}
        </div>
      )}
    </>
  );
}
