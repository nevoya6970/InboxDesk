import {
  Month, Company, Location, LastRun, UploadResult, Category, MailStatus, MailSyncResult, AuthUser
} from './types';

// Talk to the backend directly (port 8000) instead of going through the Next.js proxy
const API = typeof window !== 'undefined'
  ? `http://${window.location.hostname}:8000/api`
  : 'http://backend:8000/api';

const TOKEN_KEY = 'inboxdesk_auth_token';

export function getAuthToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token: string) {
  if (typeof window !== 'undefined') {
    localStorage.setItem(TOKEN_KEY, token);
  }
}

export function clearAuthToken() {
  if (typeof window !== 'undefined') {
    localStorage.removeItem(TOKEN_KEY);
  }
}

function authHeaders(extraHeaders: Record<string, string> = {}): Record<string, string> {
  const token = getAuthToken();
  const headers: Record<string, string> = { ...extraHeaders };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

async function handle<T = any>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = '';
    try { detail = (await res.json()).detail; } catch { /* not json */ }
    throw new Error(typeof detail === 'string' && detail ? detail : `Eroare ${res.status}`);
  }
  return res.json();
}

async function requestApi(path: string, options: RequestInit = {}): Promise<Response> {
  const directUrl = typeof window !== 'undefined'
    ? `http://${window.location.hostname}:8000/api${path}`
    : `http://backend:8000/api${path}`;

  const mergedHeaders = authHeaders((options.headers as Record<string, string>) || {});
  const reqOptions: RequestInit = { ...options, headers: mergedHeaders };

  try {
    return await fetch(directUrl, reqOptions);
  } catch (err) {
    if (typeof window !== 'undefined') {
      // Fallback through Next.js proxy on the current port (e.g. 3002)
      return await fetch(`/api${path}`, reqOptions);
    }
    throw err;
  }
}

function send(method: string, url: string, body?: unknown) {
  return requestApi(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

function authFetch(endpoint: string, options: RequestInit = {}) {
  const cleanPath = endpoint.includes('/api') ? endpoint.substring(endpoint.indexOf('/api') + 4) : endpoint;
  return requestApi(cleanPath.startsWith('/') ? cleanPath : `/${cleanPath}`, options);
}

export async function login(username: string, password: string): Promise<{ token: string; user: AuthUser }> {
  const res = await requestApi('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  const data = await handle(res);
  setAuthToken(data.token);
  return {
    token: data.token,
    user: {
      username: data.username,
      role: data.role,
      name: data.name,
    },
  };
}

export async function fetchMe(): Promise<AuthUser> {
  return handle(await requestApi('/auth/me'));
}

export function logout() {
  clearAuthToken();
}

export async function fetchMonths(): Promise<Month[]> {
  return handle(await authFetch(`${API}/months`));
}

export async function fetchCompanies(): Promise<Company[]> {
  return handle(await authFetch(`${API}/config/companies`));
}

export async function fetchLocations(): Promise<Location[]> {
  return handle(await authFetch(`${API}/config/locations`));
}

export async function fetchCategories(): Promise<Category[]> {
  return handle(await authFetch(`${API}/config/categories`));
}

export async function fetchLastRun(): Promise<LastRun> {
  return handle(await authFetch(`${API}/last-run`));
}

export async function fetchDashboard(tab: string, month: string, firma: string, loc: string): Promise<any> {
  const params = new URLSearchParams();
  if (month) params.append('month', month);
  if (firma) params.append('firma', firma);
  if (loc) params.append('loc', loc);
  const res = await authFetch(`${API}/dashboard/${tab}?${params.toString()}`);
  if (!res.ok) return null;
  return res.json();
}

export async function uploadFiles(files: File[]): Promise<UploadResult> {
  const formData = new FormData();
  files.forEach(f => formData.append('files', f));
  return handle(await requestApi('/upload', { method: 'POST', body: formData }));
}

export async function addCompany(code: string, name: string): Promise<Company> {
  return handle(await send('POST', '/config/companies', { code, name }));
}

export async function updateCompany(id: number, code: string, name: string): Promise<Company> {
  return handle(await send('PUT', `/config/companies/${id}`, { code, name }));
}

export async function deleteCompany(id: number): Promise<void> {
  await handle(await send('DELETE', `/config/companies/${id}`));
}

export async function addLocation(code: string, name: string): Promise<Location> {
  return handle(await send('POST', '/config/locations', { code, name }));
}

export async function updateLocation(id: number, code: string, name: string): Promise<Location> {
  return handle(await send('PUT', `/config/locations/${id}`, { code, name }));
}

export async function deleteLocation(id: number): Promise<void> {
  await handle(await send('DELETE', `/config/locations/${id}`));
}

export async function addCategory(name: string, keywords: string): Promise<Category> {
  return handle(await send('POST', '/config/categories', { name, keywords }));
}

export async function updateCategory(id: number, name: string, keywords: string): Promise<Category> {
  return handle(await send('PUT', `/config/categories/${id}`, { name, keywords }));
}

export async function deleteCategory(id: number): Promise<void> {
  await handle(await send('DELETE', `/config/categories/${id}`));
}

export async function setEmailCategory(emailId: number, categoryId: number | null): Promise<void> {
  await handle(await send('PUT', `/emails/${emailId}/category`, { category_id: categoryId }));
}

export async function reclassifyEmails(): Promise<{ updated: number }> {
  return handle(await send('POST', '/emails/reclassify'));
}

export async function exportPDF(month: string, firma: string, loc: string): Promise<void> {
  const params = new URLSearchParams();
  if (month) params.append('month', month);
  if (firma) params.append('firma', firma);
  if (loc) params.append('loc', loc);
  const res = await requestApi(`/export/pdf?${params.toString()}`);
  if (!res.ok) throw new Error(`Eroare ${res.status}`);
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `raport-${month || 'curent'}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function setEmailAssignee(emailId: number, assignee: string | null): Promise<void> {
  await handle(await send('PUT', `/emails/${emailId}/assignee`, { assignee }));
}

export async function fetchMailStatus(): Promise<MailStatus> {
  return handle(await authFetch(`${API}/mail/status`));
}

export async function syncMailbox(): Promise<MailSyncResult> {
  return handle(await send('POST', '/mail/sync'));
}

export async function deleteAllEmails(): Promise<{ deleted: number }> {
  return handle(await send('DELETE', '/emails'));
}
