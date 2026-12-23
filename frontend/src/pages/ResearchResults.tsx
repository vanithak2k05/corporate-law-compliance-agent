import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api } from '../lib/api';
import Page from '../components/Page';
import RunView from '../components/RunView';
import {
  Card,
  EmptyNote,
  ErrorNote,
  RunStatusBadge,
  Spinner,
  ghostButtonClass,
} from '../components/ui';
import { compact, formatDateTime } from '../lib/format';

export default function ResearchResults() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [runs, setRuns] = useState<any[]>([]);
  const [run, setRun] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listRuns()
      .then(setRuns)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!id) {
      setRun(null);
      return;
    }
    setRun(null);
    api.getRun(id).then(setRun).catch((e) => setError(e.message));
  }, [id]);

  if (loading) {
    return <Page title="Research Results"><Spinner label="Loading runs…" /></Page>;
  }

  if (id) {
    return (
      <Page
        title="Research Results"
        description="The full evidence graph for this run: every finding, the claim-level citation check, and the retrieved text each conclusion rests on."
        actions={
          <button className={ghostButtonClass} onClick={() => navigate('/results')}>
            ← All runs
          </button>
        }
      >
        {error && <ErrorNote error={error} />}
        {!run && !error ? <Spinner label="Loading run…" /> : run && <RunView run={run} />}
      </Page>
    );
  }

  return (
    <Page
      title="Research Results"
      description="Every research run is stored with its sources, evidence chunks, findings and citations, so an answer can be audited long after it was generated."
    >
      {error && <div className="mb-4"><ErrorNote error={error} /></div>}
      <Card title={`Stored runs (${runs.length})`}>
        {runs.length === 0 ? (
          <EmptyNote>No research runs stored yet.</EmptyNote>
        ) : (
          <ul className="divide-y divide-ink-100">
            {runs.map((item) => (
              <li key={item.id}>
                <button
                  onClick={() => navigate(`/results/${item.id}`)}
                  className="flex w-full items-center gap-4 py-3 text-left transition hover:bg-ink-50"
                >
                  <RunStatusBadge status={item.status} />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm text-ink-900">{item.query}</span>
                    <span className="mt-0.5 block text-[11px] text-ink-500">
                      {formatDateTime(item.createdAt)} · {item.llmProvider || '—'} /{' '}
                      {item.searchProvider || '—'}
                    </span>
                  </span>
                  <span className="shrink-0 text-xs tabular-nums text-ink-500">
                    {item.latencyMs ? `${compact(item.latencyMs)} ms` : '—'}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </Page>
  );
}
