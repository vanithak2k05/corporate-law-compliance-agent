import React from 'react';
import { RUN_STATUS_LABEL, RUN_STATUS_STYLE, STATUS_LABEL, STATUS_STYLE } from '../lib/format';

/* ------------------------------------------------------------------ */
export function Card({
  title,
  subtitle,
  actions,
  children,
  className = '',
}: {
  title?: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`rounded-xl border border-ink-200 bg-white shadow-sm ${className}`}>
      {(title || actions) && (
        <header className="flex items-start justify-between gap-4 border-b border-ink-100 px-5 py-4">
          <div>
            {title && <h2 className="text-sm font-semibold text-ink-900">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-ink-500">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className="px-5 py-4">{children}</div>
    </section>
  );
}

/* ------------------------------------------------------------------ */
export function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLE[status] ?? 'bg-slate-100 text-slate-700 ring-slate-500/20';
  return (
    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${style}`}>
      {STATUS_LABEL[status] ?? status}
    </span>
  );
}

export function RunStatusBadge({ status }: { status: string }) {
  const style = RUN_STATUS_STYLE[status] ?? 'bg-slate-100 text-slate-700 ring-slate-500/20';
  return (
    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${style}`}>
      {RUN_STATUS_LABEL[status] ?? status}
    </span>
  );
}

/**
 * Official vs secondary is the most important single signal in the UI,
 * so it gets a permanent, high-contrast badge rather than a footnote.
 */
export function AuthorityBadge({ tier }: { tier: string }) {
  const official = tier === 'official';
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${
        official
          ? 'bg-sky-50 text-sky-800 ring-sky-600/20'
          : 'bg-orange-50 text-orange-800 ring-orange-600/20'
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${official ? 'bg-sky-500' : 'bg-orange-500'}`} />
      {official ? 'Official source' : 'Secondary source'}
    </span>
  );
}

/* ------------------------------------------------------------------ */
export function CitationChip({
  refId,
  onSelect,
}: {
  refId: string;
  onSelect?: (ref: string) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onSelect?.(refId)}
      title={`Jump to evidence ${refId}`}
      className="inline-flex items-center rounded border border-sky-300 bg-sky-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-sky-800 transition hover:bg-sky-100"
    >
      {refId}
    </button>
  );
}

/** Renders prose with its [E#] markers turned into clickable chips. */
export function CitedText({
  text,
  onSelect,
  className = '',
}: {
  text: string;
  onSelect?: (ref: string) => void;
  className?: string;
}) {
  const parts = text.split(/(\[E\d+\])/g).filter(Boolean);
  return (
    <span className={className}>
      {parts.map((part, index) => {
        const match = part.match(/^\[(E\d+)\]$/);
        if (!match) return <React.Fragment key={index}>{part}</React.Fragment>;
        return (
          <span key={index} className="mx-0.5 align-baseline">
            <CitationChip refId={match[1]} onSelect={onSelect} />
          </span>
        );
      })}
    </span>
  );
}

/* ------------------------------------------------------------------ */
export function MetricTile({
  label,
  value,
  hint,
  tone = 'default',
}: {
  label: string;
  value: React.ReactNode;
  hint?: string;
  tone?: 'default' | 'good' | 'warn' | 'bad';
}) {
  const toneClass = {
    default: 'text-ink-900',
    good: 'text-emerald-700',
    warn: 'text-amber-700',
    bad: 'text-rose-700',
  }[tone];
  return (
    <div className="rounded-xl border border-ink-200 bg-white px-4 py-3 shadow-sm">
      <p className="text-[11px] font-medium uppercase tracking-wide text-ink-500">{label}</p>
      <p className={`mt-1 text-2xl font-semibold tabular-nums ${toneClass}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-ink-500">{hint}</p>}
    </div>
  );
}

/* ------------------------------------------------------------------ */
export function Spinner({ label }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-sm text-ink-600">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-ink-300 border-t-ink-700" />
      {label ?? 'Working…'}
    </div>
  );
}

export function ErrorNote({ error }: { error: string }) {
  return (
    <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
      {error}
    </div>
  );
}

export function EmptyNote({ children }: { children: React.ReactNode }) {
  return (
    <p className="rounded-lg border border-dashed border-ink-300 bg-ink-50 px-4 py-6 text-center text-sm text-ink-500">
      {children}
    </p>
  );
}

/* ------------------------------------------------------------------ */
export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <label className="block">
      <span className="text-xs font-medium text-ink-700">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-[11px] text-ink-500">{hint}</span>}
    </label>
  );
}

export const inputClass =
  'mt-1 w-full rounded-lg border border-ink-300 bg-white px-3 py-2 text-sm text-ink-900 ' +
  'placeholder:text-ink-400 focus:border-ink-600 focus:outline-none focus:ring-2 focus:ring-ink-900/10';

export const buttonClass =
  'inline-flex items-center justify-center gap-2 rounded-lg bg-ink-900 px-4 py-2 text-sm ' +
  'font-semibold text-white transition hover:bg-ink-800 disabled:cursor-not-allowed disabled:bg-ink-400';

export const ghostButtonClass =
  'inline-flex items-center justify-center gap-2 rounded-lg border border-ink-300 bg-white px-3 py-1.5 ' +
  'text-sm font-medium text-ink-700 transition hover:bg-ink-50 disabled:cursor-not-allowed disabled:opacity-50';
