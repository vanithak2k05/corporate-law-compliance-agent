import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import Page from '../components/Page';
import {
  Card,
  EmptyNote,
  ErrorNote,
  MetricTile,
  Spinner,
  buttonClass,
  ghostButtonClass,
} from '../components/ui';
import { compact, formatDateTime, percent } from '../lib/format';

/**
 * Metric definitions live next to the numbers on purpose. A metric with
 * no stated definition is not auditable, and two of these (precision@k,
 * context relevance) are easy to misread without the caveat.
 */
const GROUPS: {
  key: string;
  title: string;
  note?: string;
  rows: [string, string, string, 'higher' | 'lower'][];
}[] = [
  {
    key: 'hallucination',
    title: 'Hallucination & reliability',
    rows: [
      ['faithfulness', 'Faithfulness', 'Share of summary claims whose content is entailed by the evidence they cite.', 'higher'],
      ['unsupported_claim_rate', 'Unsupported claim rate', 'Share of claims that failed the support check and were flagged.', 'lower'],
      ['citation_precision', 'Citation precision', 'Share of citations that resolve to a chunk actually supporting the claim.', 'higher'],
      ['citation_coverage', 'Citation coverage', 'Share of statutory claims carrying at least one citation.', 'higher'],
      ['source_authority_rate', 'Source authority rate', 'Share of cited evidence that came from an official publisher.', 'higher'],
      ['section_verification_rate', 'Section verification rate', 'Share of cited chunks whose section number was found in the retrieved text.', 'higher'],
    ],
  },
  {
    key: 'retrieval',
    title: 'Retrieval quality',
    note:
      'precision@k is structurally capped: most gold sets name one or two documents while k is 10, so a perfect run still scores low. precision@1 and MRR are the meaningful ranking measures here.',
    rows: [
      ['precision_at_1', 'Precision@1', 'Is the top-ranked chunk one of the gold documents?', 'higher'],
      ['precision_at_3', 'Precision@3', 'Gold documents among the top three retrieved chunks.', 'higher'],
      ['precision_at_k', 'Precision@k', 'Gold documents among all k retrieved chunks.', 'higher'],
      ['recall_at_k', 'Recall@k', 'Share of gold documents that were retrieved at all.', 'higher'],
      ['mrr', 'MRR', 'Mean reciprocal rank of the first gold document.', 'higher'],
      ['context_relevance', 'Context relevance', 'Share of retrieved chunks that are on-topic for the query.', 'higher'],
    ],
  },
  {
    key: 'applicability',
    title: 'Applicability accuracy',
    rows: [
      ['classification_accuracy', 'Classification accuracy', 'Applicable / conditional / not applicable matched the hand-verified label.', 'higher'],
      ['threshold_extraction_accuracy', 'Threshold extraction', 'The numeric threshold reported matches the statute.', 'higher'],
      ['legal_section_accuracy', 'Legal section accuracy', 'The act and section cited are the correct ones.', 'higher'],
      ['effective_date_accuracy', 'Effective date accuracy', 'The effective or amendment date reported is correct.', 'higher'],
    ],
  },
];

function MetricRow({
  label,
  value,
  definition,
  direction,
}: {
  label: string;
  value: number | undefined;
  definition: string;
  direction: 'higher' | 'lower';
}) {
  const numeric = Number(value ?? 0);
  const good = direction === 'higher' ? numeric >= 0.9 : numeric <= 0.1;
  const fair = direction === 'higher' ? numeric >= 0.7 : numeric <= 0.25;
  const tone = good ? 'text-emerald-700' : fair ? 'text-amber-700' : 'text-rose-700';
  const bar = good ? 'bg-emerald-500' : fair ? 'bg-amber-500' : 'bg-rose-500';

  return (
    <div className="border-b border-ink-100 py-2.5 last:border-0">
      <div className="flex items-baseline justify-between gap-4">
        <p className="text-sm font-medium text-ink-900">{label}</p>
        <p className={`shrink-0 text-sm font-semibold tabular-nums ${tone}`}>
          {percent(value)}
        </p>
      </div>
      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-ink-100">
        <div className={`h-full ${bar}`} style={{ width: `${Math.min(100, numeric * 100)}%` }} />
      </div>
      <p className="mt-1.5 text-[11px] leading-relaxed text-ink-500">{definition}</p>
    </div>
  );
}

export default function EvaluationDashboard() {
  const [benchmark, setBenchmark] = useState<any>(null);
  const [report, setReport] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    const [cases, latest, runs] = await Promise.all([
      api.benchmark(),
      api.evalLatest().catch(() => null),
      api.evalRuns().catch(() => []),
    ]);
    setBenchmark(cases);
    setReport(latest);
    setHistory(runs);
    setLoading(false);
  };

  useEffect(() => {
    load().catch((e) => {
      setError(e.message);
      setLoading(false);
    });
  }, []);

  const runBenchmark = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await api.runEvaluation({ label: `benchmark ${new Date().toISOString()}` });
      setReport(result);
      setHistory(await api.evalRuns());
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <Page title="Evaluation Dashboard"><Spinner label="Loading benchmark…" /></Page>;
  }

  const metrics = report?.metrics ?? null;
  const system = metrics?.system ?? null;
  const byScenario: Record<string, any> = metrics?.by_scenario ?? {};

  return (
    <Page
      title="Evaluation Dashboard"
      description={
        benchmark
          ? `${benchmark.total} hand-verified benchmark queries across ${benchmark.scenarios.length} scenarios. Every expected answer was derived from the statutes by hand before the pipeline was run against them.`
          : 'Benchmark not available.'
      }
      actions={
        <button className={buttonClass} onClick={runBenchmark} disabled={busy}>
          {busy ? 'Running benchmark…' : 'Run benchmark'}
        </button>
      }
    >
      {error && <div className="mb-4"><ErrorNote error={error} /></div>}

      {busy && (
        <div className="mb-6">
          <Card>
            <Spinner label="Executing every benchmark case end to end. This runs the full workflow per query." />
          </Card>
        </div>
      )}

      {!report ? (
        <Card>
          <EmptyNote>
            No benchmark run stored yet. Press <strong>Run benchmark</strong> to execute all{' '}
            {benchmark?.total ?? ''} cases and populate the metrics.
          </EmptyNote>
        </Card>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricTile
              label="Cases passed"
              value={`${metrics?.passed ?? 0} / ${metrics?.total_queries ?? 0}`}
              hint={`Pass rate ${percent(metrics?.pass_rate)}`}
              tone={metrics?.pass_rate === 1 ? 'good' : 'warn'}
            />
            <MetricTile
              label="Avg latency"
              value={`${compact(Math.round(system?.avg_latency_ms ?? 0))} ms`}
              hint={`p95 ${compact(Math.round(system?.p95_latency_ms ?? 0))} ms`}
            />
            <MetricTile
              label="Avg tokens / query"
              value={compact(Math.round(system?.avg_total_tokens ?? 0))}
              hint={`$${Number(system?.avg_cost_usd ?? 0).toFixed(5)} per query`}
            />
            <MetricTile
              label="Failure rate"
              value={percent(system?.failure_rate)}
              hint={`Total spend $${Number(system?.total_cost_usd ?? 0).toFixed(4)}`}
              tone={Number(system?.failure_rate ?? 0) === 0 ? 'good' : 'bad'}
            />
          </div>

          <p className="mt-3 text-xs text-ink-500">
            Run {report.label} · {formatDateTime(report.startedAt)} · dataset{' '}
            {report.datasetVersion} · providers {report.llmProvider} / {report.searchProvider}
          </p>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            {GROUPS.map((group) => (
              <Card key={group.key} title={group.title} subtitle={group.note}>
                <div>
                  {group.rows.map(([key, label, definition, direction]) => (
                    <MetricRow
                      key={key}
                      label={label}
                      value={metrics?.[group.key]?.[key]}
                      definition={definition}
                      direction={direction}
                    />
                  ))}
                </div>
              </Card>
            ))}
          </div>

          {Object.keys(byScenario).length > 0 && (
            <Card className="mt-6" title="Pass rate by scenario">
              <ul className="space-y-2.5">
                {Object.entries(byScenario).map(([scenario, bucket]: any) => (
                  <li key={scenario}>
                    <div className="flex items-baseline justify-between text-xs">
                      <span className="font-medium text-ink-800">
                        {scenario.replace(/_/g, ' ')}
                      </span>
                      <span className="tabular-nums text-ink-600">
                        {bucket.passed} / {bucket.total}
                      </span>
                    </div>
                    <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-ink-100">
                      <div
                        className={bucket.pass_rate === 1 ? 'h-full bg-emerald-500' : 'h-full bg-amber-500'}
                        style={{ width: `${bucket.pass_rate * 100}%` }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          )}

          <Card className="mt-6" title={`Per-case results (${(report.results ?? []).length})`}>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-ink-200 text-[11px] uppercase tracking-wide text-ink-500">
                    <th className="py-2 pr-3 font-medium">Case</th>
                    <th className="py-2 pr-3 font-medium">Scenario</th>
                    <th className="py-2 pr-3 font-medium">Query</th>
                    <th className="py-2 pr-3 font-medium">Faithful</th>
                    <th className="py-2 pr-3 font-medium">P@1</th>
                    <th className="py-2 pr-3 font-medium">Class.</th>
                    <th className="py-2 pr-3 font-medium">Latency</th>
                    <th className="py-2 font-medium">Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {(report.results ?? []).map((row: any) => (
                    <tr key={row.caseId} className={row.passed ? '' : 'bg-rose-50/60'}>
                      <td className="py-2 pr-3 font-mono font-medium text-ink-900">{row.caseId}</td>
                      <td className="py-2 pr-3 text-ink-600">
                        {(row.scenario ?? '').replace(/_/g, ' ')}
                      </td>
                      <td className="max-w-sm py-2 pr-3 text-ink-700">
                        {row.runId ? (
                          <Link className="hover:underline" to={`/results/${row.runId}`} title={row.query}>
                            {row.query}
                          </Link>
                        ) : (
                          row.query
                        )}
                      </td>
                      <td className="py-2 pr-3 tabular-nums text-ink-700">
                        {percent(row.metrics?.reliability?.faithfulness, 0)}
                      </td>
                      <td className="py-2 pr-3 tabular-nums text-ink-700">
                        {percent(row.metrics?.retrieval?.precision_at_1, 0)}
                      </td>
                      <td className="py-2 pr-3 tabular-nums text-ink-700">
                        {percent(row.metrics?.applicability?.classification_accuracy, 0)}
                      </td>
                      <td className="py-2 pr-3 tabular-nums text-ink-700">
                        {compact(row.metrics?.system?.latency_ms)} ms
                      </td>
                      <td className="py-2">
                        <span
                          className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                            row.passed
                              ? 'bg-emerald-50 text-emerald-800 ring-1 ring-inset ring-emerald-600/20'
                              : 'bg-rose-50 text-rose-800 ring-1 ring-inset ring-rose-600/20'
                          }`}
                          title={(row.diagnostics?.failures ?? []).join('; ')}
                        >
                          {row.passed ? 'pass' : 'fail'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}

      {history.length > 1 && (
        <Card className="mt-6" title="Run history">
          <ul className="divide-y divide-ink-100">
            {history.map((item) => (
              <li key={item.id} className="flex items-center gap-3 py-2 text-xs">
                <span className="w-44 shrink-0 text-ink-500">{formatDateTime(item.startedAt)}</span>
                <span className="min-w-0 flex-1 truncate text-ink-800">{item.label}</span>
                <span className="shrink-0 tabular-nums text-ink-600">
                  {percent(item.metrics?.pass_rate)}
                </span>
                <button
                  className={ghostButtonClass}
                  onClick={() => api.getEvalRun(item.id).then(setReport).catch((e) => setError(e.message))}
                >
                  View
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {benchmark && (
        <Card className="mt-6" title={`Benchmark set (${benchmark.total} cases, v${benchmark.version})`}>
          <ul className="divide-y divide-ink-100">
            {benchmark.cases.map((item: any) => (
              <li key={item.id} className="flex gap-3 py-2 text-xs">
                <span className="w-10 shrink-0 font-mono font-medium text-ink-900">{item.id}</span>
                <span className="w-40 shrink-0 text-ink-600">
                  {item.scenario.replace(/_/g, ' ')}
                </span>
                <span className="min-w-0 flex-1 text-ink-800">{item.query}</span>
                <span className="w-28 shrink-0 text-right text-ink-500">
                  {item.company ?? 'no profile'}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </Page>
  );
}
