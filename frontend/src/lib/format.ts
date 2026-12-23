/** Display helpers shared across screens. */

export const STATUS_LABEL: Record<string, string> = {
  applicable: 'Applicable',
  conditional: 'Conditional',
  not_applicable: 'Not applicable',
  not_established: 'Not established',
};

/**
 * One colour per applicability state, used everywhere so the meaning is
 * learned once. Amber for "conditional" is deliberate: it reads as
 * "needs your attention", which is exactly right for a result that is
 * waiting on a figure the user has not supplied.
 */
export const STATUS_STYLE: Record<string, string> = {
  applicable: 'bg-emerald-50 text-emerald-800 ring-emerald-600/20',
  conditional: 'bg-amber-50 text-amber-900 ring-amber-600/30',
  not_applicable: 'bg-slate-100 text-slate-700 ring-slate-500/20',
  not_established: 'bg-violet-50 text-violet-800 ring-violet-600/20',
};

export const STATUS_BAR: Record<string, string> = {
  applicable: 'bg-emerald-500',
  conditional: 'bg-amber-500',
  not_applicable: 'bg-slate-400',
  not_established: 'bg-violet-500',
};

export const RUN_STATUS_STYLE: Record<string, string> = {
  completed: 'bg-emerald-50 text-emerald-800 ring-emerald-600/20',
  insufficient_evidence: 'bg-amber-50 text-amber-900 ring-amber-600/30',
  out_of_scope: 'bg-slate-100 text-slate-700 ring-slate-500/20',
  failed: 'bg-rose-50 text-rose-800 ring-rose-600/20',
  running: 'bg-sky-50 text-sky-800 ring-sky-600/20',
  pending: 'bg-slate-100 text-slate-600 ring-slate-500/20',
};

export const RUN_STATUS_LABEL: Record<string, string> = {
  completed: 'Completed',
  insufficient_evidence: 'Insufficient evidence',
  out_of_scope: 'Out of scope',
  failed: 'Failed',
  running: 'Running',
  pending: 'Pending',
};

export const COMPANY_TYPE_LABEL: Record<string, string> = {
  private_limited: 'Private limited',
  public_limited: 'Public limited (unlisted)',
  listed_public: 'Listed public',
  opc: 'One Person Company',
  llp: 'LLP',
  section_8: 'Section 8 company',
  partnership: 'Partnership',
};

export function formatDate(value?: string | null): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function formatDateTime(value?: string | null): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function percent(value?: number | null, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return `${(value * 100).toFixed(digits)}%`;
}

export function crore(value?: number | null): string {
  if (value === null || value === undefined) return 'not provided';
  return `₹${Number(value).toLocaleString('en-IN')} Cr`;
}

export function compact(value?: number | null): string {
  if (value === null || value === undefined) return '—';
  return Number(value).toLocaleString('en-IN');
}

/** Split "...text [E1][E4]" into prose plus the referenced chunk ids. */
export function splitCitations(text: string): { body: string; refs: string[] } {
  const refs = Array.from(new Set((text.match(/\[E\d+\]/g) ?? []).map((r) => r.slice(1, -1))));
  return { body: text.replace(/\s*\[E\d+\]/g, '').trim(), refs };
}
