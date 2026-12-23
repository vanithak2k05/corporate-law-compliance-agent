import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import Page from '../components/Page';
import {
  Card,
  ErrorNote,
  EmptyNote,
  MetricTile,
  RunStatusBadge,
  Spinner,
} from '../components/ui';
import { STATUS_BAR, STATUS_LABEL, compact, formatDateTime } from '../lib/format';

const ORDER = ['applicable', 'conditional', 'not_applicable', 'not_established'];

export default function Dashboard() {
  const [data, setData] = useState<any>(null);
  const [evaluation, setEvaluation] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setError(e.message));
    // The latest benchmark is informational; its absence is not an error.
    api.evalLatest().then(setEvaluation).catch(() => setEvaluation(null));
  }, []);

  if (error) return <Page title="Dashboard"><ErrorNote error={error} /></Page>;
  if (!data) return <Page title="Dashboard"><Spinner label="Loading activity…" /></Page>;

  const breakdown: Record<string, number> = data.statusBreakdown ?? {};
  const total = ORDER.reduce((sum, key) => sum + (breakdown[key] ?? 0), 0);
  const reliability = evaluation?.metrics?.hallucination ?? null;

  return (
    <Page
      title="Dashboard"
      description="Research activity across every saved company profile, and the reliability of the last benchmark run."
    >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile label="Research runs" value={compact(data.totalRuns)} />
        <MetricTile label="Findings produced" value={compact(data.totalFindings)} />
        <MetricTile label="Company profiles" value={compact(data.companies)} />
        <MetricTile
          label="Avg latency"
          value={`${compact(data.avgLatencyMs)} ms`}
          hint={`Total spend $${Number(data.totalCostUsd ?? 0).toFixed(4)}`}
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-5">
        <Card
          className="lg:col-span-3"
          title="Applicability breakdown"
          subtitle={`${compact(total)} findings across all runs`}
        >
          {total === 0 ? (
            <EmptyNote>
              No findings yet. Ask a question on the{' '}
              <Link className="font-medium text-ink-900 underline" to="/research">
                AI Legal Research
              </Link>{' '}
              screen.
            </EmptyNote>
          ) : (
            <>
              <div className="flex h-3 overflow-hidden rounded-full bg-ink-100">
                {ORDER.map((key) => {
                  const value = breakdown[key] ?? 0;
                  if (!value) return null;
                  return (
                    <div
                      key={key}
                      className={STATUS_BAR[key]}
                      style={{ width: `${(value / total) * 100}%` }}
                      title={`${STATUS_LABEL[key]}: ${value}`}
                    />
                  );
                })}
              </div>
              <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-4">
                {ORDER.map((key) => (
                  <div key={key}>
                    <dt className="flex items-center gap-1.5 text-[11px] text-ink-600">
                      <span className={`h-2 w-2 rounded-full ${STATUS_BAR[key]}`} />
                      {STATUS_LABEL[key]}
                    </dt>
                    <dd className="mt-0.5 text-lg font-semibold tabular-nums text-ink-900">
                      {compact(breakdown[key] ?? 0)}
                    </dd>
                  </div>
                ))}
              </dl>
            </>
          )}
        </Card>

        <Card
          className="lg:col-span-2"
          title="Reliability (last benchmark)"
          subtitle={evaluation ? `${evaluation.totalQueries} verified queries` : 'Not run yet'}
          actions={
            <Link className="text-xs font-medium text-ink-700 underline" to="/evaluation">
              Open
            </Link>
          }
        >
          {!reliability ? (
            <EmptyNote>
              Run the benchmark from the{' '}
              <Link className="font-medium text-ink-900 underline" to="/evaluation">
                Evaluation
              </Link>{' '}
              screen to populate these numbers.
            </EmptyNote>
          ) : (
            <dl className="space-y-2.5">
              {[
                ['Faithfulness', reliability.faithfulness],
                ['Citation precision', reliability.citation_precision],
                ['Citation coverage', reliability.citation_coverage],
                ['Source authority', reliability.source_authority_rate],
                ['Unsupported claims', reliability.unsupported_claim_rate],
              ].map(([label, value]: any) => (
                <div key={label}>
                  <div className="flex items-baseline justify-between text-xs">
                    <dt className="text-ink-600">{label}</dt>
                    <dd className="font-semibold tabular-nums text-ink-900">
                      {(Number(value ?? 0) * 100).toFixed(1)}%
                    </dd>
                  </div>
                  <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-ink-100">
                    <div
                      className={label === 'Unsupported claims' ? 'h-full bg-rose-400' : 'h-full bg-emerald-500'}
                      style={{ width: `${Math.min(100, Number(value ?? 0) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </dl>
          )}
        </Card>
      </div>

      <Card className="mt-6" title="Recent research runs">
        {(data.recentRuns ?? []).length === 0 ? (
          <EmptyNote>Nothing yet.</EmptyNote>
        ) : (
          <ul className="divide-y divide-ink-100">
            {data.recentRuns.map((run: any) => (
              <li key={run.id} className="flex items-center gap-4 py-2.5">
                <RunStatusBadge status={run.status} />
                <Link
                  to={`/results/${run.id}`}
                  className="min-w-0 flex-1 truncate text-sm text-ink-800 hover:underline"
                  title={run.query}
                >
                  {run.query}
                </Link>
                <span className="shrink-0 text-xs tabular-nums text-ink-500">
                  {run.latencyMs ? `${compact(run.latencyMs)} ms` : '—'}
                </span>
                <span className="hidden shrink-0 text-xs text-ink-500 sm:block">
                  {formatDateTime(run.createdAt)}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </Page>
  );
}
