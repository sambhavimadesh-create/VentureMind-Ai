let cachedApiKey: string | null = null;

export function getStoredApiKey(): string {
  return localStorage.getItem('vm_api_key') || cachedApiKey || '';
}

export function setStoredApiKey(key: string): void {
  localStorage.setItem('vm_api_key', key);
  cachedApiKey = key;
}

export async function ensureApiKey(): Promise<string> {
  const existing = getStoredApiKey();
  if (existing) return existing;
  try {
    const res = await fetch('/api/public-config');
    if (res.ok) {
      const data = await res.json();
      if (data.api_key) {
        cachedApiKey = data.api_key;
        return data.api_key;
      }
    }
  } catch {
    // ignore
  }
  return '';
}

export class ApiError extends Error {
  status: number;
  fields: Array<{ field: string; message: string }>;
  constructor(message: string, status: number, fields: Array<{ field: string; message: string }> = []) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method || 'GET').toUpperCase();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };

  if (method !== 'GET' && method !== 'HEAD') {
    const key = await ensureApiKey();
    if (key) {
      headers['X-API-Key'] = key;
    }
  }

  const res = await fetch(`/api${path}`, { ...options, headers });
  const text = await res.text();
  let json: any = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = null;
  }

  if (!res.ok) {
    const detail = json?.detail || json || {};
    const msg = detail?.error || json?.error || `Request failed (${res.status})`;
    const fields = detail?.fields || json?.fields || [];
    throw new ApiError(msg, res.status, fields);
  }
  return json as T;
}

export function formatINR(value: number | null | undefined, showDecimals = false): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const sign = value < 0 ? '-' : '';
  const absVal = Math.abs(value);
  const formatted = new Intl.NumberFormat('en-IN', {
    maximumFractionDigits: showDecimals ? 2 : 0,
    minimumFractionDigits: showDecimals ? 2 : 0,
  }).format(absVal);
  return `${sign}₹${formatted}`;
}

export function formatINRCompact(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const abs = Math.abs(value);
  const sign = value < 0 ? '-' : '';
  if (abs >= 1e7) return `${sign}₹${(abs / 1e7).toFixed(2)} Cr`;
  if (abs >= 1e5) return `${sign}₹${(abs / 1e5).toFixed(2)} L`;
  return formatINR(value);
}
