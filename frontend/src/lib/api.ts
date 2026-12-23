/** Thin fetch wrapper around the NestJS API (same origin, /api). */

const BASE = import.meta.env.VITE_API_BASE ?? '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body?.detail?.message ?? body?.message ?? body?.detail ?? detail;
      if (Array.isArray(detail)) detail = detail.join('; ');
    } catch {
      /* response had no JSON body */
    }
    throw new Error(`${response.status}: ${detail}`);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<any>('/health'),
  config: () => request<any>('/health/config'),

  // companies
  listCompanies: () => request<any[]>('/companies'),
  getCompany: (id: string) => request<any>(`/companies/${id}`),
  createCompany: (body: any) =>
    request<any>('/companies', { method: 'POST', body: JSON.stringify(body) }),
  updateCompany: (id: string, body: any) =>
    request<any>(`/companies/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteCompany: (id: string) => request<void>(`/companies/${id}`, { method: 'DELETE' }),

  // research
  dashboard: () => request<any>('/research/dashboard'),
  listRuns: (limit = 50) => request<any[]>(`/research?limit=${limit}`),
  getRun: (id: string) => request<any>(`/research/${id}`),
  research: (body: { query: string; companyId?: string; company?: any; topK?: number }) =>
    request<any>('/research', { method: 'POST', body: JSON.stringify(body) }),
  corpus: () => request<any>('/research/corpus'),

  // evaluation
  benchmark: () => request<any>('/evaluation/benchmark'),
  evalRuns: () => request<any[]>('/evaluation/runs'),
  evalLatest: () => request<any>('/evaluation/latest'),
  getEvalRun: (id: string) => request<any>(`/evaluation/runs/${id}`),
  runEvaluation: (body: { label?: string; caseIds?: string[] }) =>
    request<any>('/evaluation/run', { method: 'POST', body: JSON.stringify(body) }),
};
