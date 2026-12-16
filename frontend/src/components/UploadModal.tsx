'use client';
import { useState } from 'react';
import { UploadResult } from '@/lib/types';
import { uploadFiles } from '@/lib/api';

export default function UploadModal({ onClose, onSuccess }: { onClose: () => void, onSuccess: () => void }) {
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<UploadResult | null>(null);
  const [isDrag, setIsDrag] = useState(false);

  const [error, setError] = useState('');

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDrag(false);
    if (e.dataTransfer.files) {
      setFiles(Array.from(e.dataTransfer.files));
    }
  };

  const doUpload = async () => {
    if (!files.length) return;
    setUploading(true);
    setError('');
    try {
      const res = await uploadFiles(files);
      setResult(res);
      onSuccess();
    } catch (err: any) {
      setError(err?.message || 'Încărcarea a eșuat');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <h2>Încarcă rapoarte e-mail</h2>
        
        {!result ? (
          <>
            <div 
              className={`dropzone ${isDrag ? 'active' : ''}`}
              onDragOver={e => { e.preventDefault(); setIsDrag(true); }}
              onDragLeave={() => setIsDrag(false)}
              onDrop={handleDrop}
              onClick={() => document.getElementById('file-upload')?.click()}
            >
              <input 
                id="file-upload" 
                type="file" 
                multiple 
                accept=".eml,.msg" 
                onChange={e => e.target.files && setFiles(Array.from(e.target.files))} 
              />
              <p>Trage fișierele aici sau click pentru selectare</p>
              {files.length > 0 && <p className="muted small">{files.length} fișiere selectate</p>}
            </div>
            
            {error && <div className="notice" style={{ marginTop: 12, color: 'var(--crit)', borderColor: 'var(--crit-line)', background: 'var(--crit-bg)' }}>{error}</div>}

            <div className="modal-actions">
              <button className="btn" onClick={onClose}>Anulează</button>
              <button className="btn primary" onClick={doUpload} aria-busy={uploading} disabled={files.length === 0 || uploading}>
                {uploading ? 'Se încarcă...' : 'Încarcă'}
              </button>
            </div>
          </>
        ) : (
          <>
            <div className="upload-result">
              <div className="stat"><span>Procesate:</span> <b>{result.total}</b></div>
              <div className="stat"><span>Noi:</span> <b>{result.new}</b></div>
              <div className="stat"><span>Duplicate:</span> <b>{result.duplicate}</b></div>
              <div className="stat"><span>Necategorizate (de setat manual în Rapoarte):</span> <b>{result.unclassified}</b></div>
              {result.errors.length > 0 && (
                <div style={{ color: 'var(--crit)', fontSize: 13, marginTop: 6 }}>
                  <b>Erori ({result.errors.length}):</b>
                  <ul style={{ margin: '4px 0 0', paddingLeft: 18 }}>
                    {result.errors.map((er, i) => <li key={i}>{er}</li>)}
                  </ul>
                </div>
              )}
            </div>
            <div className="modal-actions">
              <button className="btn primary" onClick={onClose}>Închide</button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
