export interface AuthUser {
  username: string;
  role: 'admin' | 'tehnician';
  name: string;
}

export interface Month {
  id: string;
  label: string;
}

export interface Company {
  id: number;
  code: string;
  name: string;
}

export interface Location {
  id: number;
  code: string;
  name: string;
}

export interface Category {
  id: number;
  name: string;
  keywords: string;
}

export interface LastRun {
  at: string | null;
  new: number;
  duplicate: number;
  unclassified: number;
  errors: string[];
  per_type: Record<string, number>;
}

export interface UploadResult {
  total: number;
  new: number;
  duplicate: number;
  unclassified: number;
  errors: string[];
}

export interface KPI {
  label: string;
  value: number | string;
  sub?: string;
  variant?: 'crit' | 'warn' | 'ok' | 'neutral';
}

export interface TopUser {
  name: string;
  count: number;
}

export interface DashboardSummary {
  kpis: KPI[];
  top_issues: any[];
  by_category: Record<string, number>;
  by_assignee?: Record<string, number>;
  top_users?: TopUser[];
  by_company?: Record<string, number>;
  by_location?: Record<string, number>;
}

export interface ReportRow {
  id: number;
  filename: string;
  subject: string;
  sender: string;
  received_date: string;
  category_name: string | null;
  category_id: number | null;
  firma_code: string | null;
  loc_code: string | null;
  assignee: string | null;
}

export interface DashboardReports {
  reports: ReportRow[];
}

export interface MailSyncResult {
  ok: boolean;
  at?: string;
  new?: number;
  duplicate?: number;
  uncategorized?: number;
  error?: string;
  busy?: boolean;
  configured?: boolean;
}

export interface MailStatus {
  configured: boolean;
  mailbox: string;
  folder: string;
  interval_minutes: number;
  last: MailSyncResult | null;
}

