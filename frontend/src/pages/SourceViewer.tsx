import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../lib/api';
import Page from '../components/Page';
import {
  AuthorityBadge,
  Card,
  EmptyNote,
  ErrorNote,
  Spinner,
  inputClass,
} from '../components/ui';
import { formatDate } from '../lib/format';

/* ------------------------------------------------------------------ */
/** Sources actually retrieved for one run, with their verified chunks. */
function RunSources({ runId }: { runId: string }) {
  const [run, setRun] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getRun(runId).then(setRun).catch((e) => setError(e.message));
  }, [runId]);

  if (error) return <ErrorNote error={error} />;
  if (!run) return <Spinner label="Loading run sources…" />;

  const chunksBySource = new Map<string, any[]>();
  for (const chunk of run.evidence ?? []) {
    const list = chunksBySource.get(chunk.sourceId) ?? [];
    list.push(chunk);
    chunksBySource.set(chunk.sourceId, list);
  }

  return (
    <div className="space-y-4">
      <Card title="Run context">
        <p className="text-sm text-ink-800">{run.query}</p>
        <p className="mt-2 text-xs text-ink-500">
          {(run.sources ?? []).length} sources ·{' '}
          {run.counts?.officialSources ?? 0} official ·{' '}
          {(run.evidence ?? []).length} evidence chunks ·{' '}
          <Link className="underline hover:text-ink-800" to={`/results/${run.id}`}>
            open full result
          </Link>
        </p>
      </Card>

      {(run.sources ?? []).length === 0 ? (
        <EmptyNote>This run retrieved no sources.</EmptyNote>
      ) : (
        (run.sources ?? []).map((source: any) => {
          const chunks = chunksBySource.get(source.id) ?? [];
          return (
            <Card key={source.id}>
              <div className="flex flex-wrap items-center gap-2">
                <AuthorityBadge tier={source.authorityTier} />
                <span className="text-[11px] tabular-nums text-ink-500">
                  authority {Number(source.authorityScore ?? 0).toFixed(2)}
                </span>
                {source.isStale && (
                  <span className="rounded bg-orange-100 px-1.5 py-0.5 text-[11px] font-medium text-orange-900">
                    Possibly outdated
                  </span>
                )}
                <span className="ml-auto text-[11px] text-ink-500">
                  retrieved {formatDate(source.retrievedAt)}
                </span>
              </div>

              <h3 className="mt-2 text-sm font-semibold text-ink-900">
                {source.title ?? source.domain}
              </h3>
              <p className="mt-0.5 text-xs text-ink-600">
                {source.publisher ?? source.domain}
                {source.effectiveDate ? ` · effective ${formatDate(source.effectiveDate)}` : ''}
                {source.publishedAt ? ` · published ${formatDate(source.publishedAt)}` : ''}
              </p>
              <a
                href={source.url}
                target="_blank"
                rel="noreferrer noopener"
                className="mt-1 block break-all text-xs text-sky-700 underline hover:text-sky-900"
              >
                {source.url}
              </a>

              {chunks.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-ink-100 pt-3">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-ink-500">
                    Evidence taken from this source
                  </p>
                  {chunks.map((chunk: any) => (
                    <div key={chunk.ref} className="rounded-lg bg-ink-50 px-3 py-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded border border-sky-300 bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-sky-800">
                          {chunk.ref}
                        </span>
                        <span className="text-[11px] font-medium text-ink-700">
                          {chunk.sectionRef ?? chunk.actName ?? '—'}
                        </span>
                        <span
                          className={`ml-auto text-[11px] font-medium ${
                            chunk.sectionVerified ? 'text-emerald-700' : 'text-rose-700'
                          }`}
                        >
                          {chunk.sectionVerified ? 'verified' : 'not verified'}
                        </span>
                      </div>
                      <p className="mt-1.5 excerpt text-ink-700">{chunk.text}</p>
                    </div>
                  ))}
                </div>
              )}

              {source.rawExcerpt && (
                <details className="mt-3 border-t border-ink-100 pt-3">
                  <summary className="cursor-pointer text-xs font-medium text-ink-700">
                    Raw retrieved excerpt
                  </summary>
                  <p className="mt-2 excerpt text-ink-600">{source.rawExcerpt}</p>
                </details>
              )}
            </Card>
          );
        })
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
export default function SourceViewer() {
  const { runId } = useParams();
  const [corpus, setCorpus] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [tier, setTier] = useState('all');

  useEffect(() => {
    api.corpus().then(setCorpus).catch((e) => setError(e.message));
  }, []);

  const documents = useMemo(() => {
    const list: any[] = corpus?.documents ?? [];
    const needle = search.trim().toLowerCase();
    return list.filter((doc) => {
      if (tier !== 'all' && doc.authority_tier !== tier) return false;
      if (!needle) return true;
      return [doc.act, doc.section, doc.title, doc.rule_ref, doc.publisher, doc.locator]
        .filter(Boolean)
        .some((field: string) => field.toLowerCase().includes(needle));
    });
  }, [corpus, search, tier]);

  if (runId) {
    return (
      <Page
        title="Source Viewer"
        description="Sources retrieved for a single research run, with the exact passages each citation points at."
        actions={
          <Link className="text-xs font-medium text-ink-700 underline" to="/sources">
            Statutory index →
          </Link>
        }
      >
        <RunSources runId={runId} />
      </Page>
    );
  }

  if (error) return <Page title="Source Viewer"><ErrorNote error={error} /></Page>;
  if (!corpus) return <Page title="Source Viewer"><Spinner label="Loading statutory index…" /></Page>;

  return (
    <Page
      title="Source Viewer"
      description="The cached statutory index the agent falls back on when live web search is not configured. Each entry names the publisher's official page plus a locator for the exact instrument and section."
    >
      <Card className="mb-6">
        <div className="flex flex-wrap items-end gap-3">
          <label className="min-w-[16rem] flex-1">
            <span className="text-xs font-medium text-ink-700">Search</span>
            <input
              className={inputClass}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Section 135, POSH, Factories Act…"
            />
          </label>
          <label>
            <span className="text-xs font-medium text-ink-700">Authority</span>
            <select className={inputClass} value={tier} onChange={(e) => setTier(e.target.value)}>
              <option value="all">All sources</option>
              <option value="official">Official only</option>
              <option value="secondary">Secondary only</option>
            </select>
          </label>
          <p className="pb-2 text-xs text-ink-600">
            {documents.length} of {corpus.documents.length} · corpus {corpus.version}
          </p>
        </div>
        <p className="mt-3 border-t border-ink-100 pt-3 text-[11px] leading-relaxed text-ink-500">
          {corpus.disclaimer}
        </p>
      </Card>

      {documents.length === 0 ? (
        <EmptyNote>Nothing matches that filter.</EmptyNote>
      ) : (
        <ul className="space-y-2">
          {documents.map((doc) => (
            <li key={doc.id} className="rounded-xl border border-ink-200 bg-white px-4 py-3 shadow-sm">
              <div className="flex flex-wrap items-center gap-2">
                <AuthorityBadge tier={doc.authority_tier} />
                {doc.has_rule && (
                  <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-[11px] font-medium text-emerald-800 ring-1 ring-inset ring-emerald-600/20">
                    Machine-checkable rule
                  </span>
                )}
                {(doc.legal_domains ?? []).map((domain: string) => (
                  <span key={domain} className="rounded bg-ink-100 px-1.5 py-0.5 text-[11px] text-ink-600">
                    {domain}
                  </span>
                ))}
              </div>

              <h3 className="mt-2 text-sm font-semibold text-ink-900">
                {doc.act}
                {doc.section && <span className="font-normal text-ink-600"> · {doc.section}</span>}
                {doc.rule_ref && !doc.section && (
                  <span className="font-normal text-ink-600"> · {doc.rule_ref}</span>
                )}
              </h3>
              <p className="mt-0.5 text-xs text-ink-700">{doc.title}</p>
              {doc.threshold_text && (
                <p className="mt-1.5 text-xs text-ink-600">
                  <span className="font-medium text-ink-700">Threshold: </span>
                  {doc.threshold_text}
                </p>
              )}
              <p className="mt-1.5 text-[11px] text-ink-500">
                {doc.publisher}
                {doc.effective_date ? ` · effective ${formatDate(doc.effective_date)}` : ''}
                {doc.last_amended ? ` · last amended ${formatDate(doc.last_amended)}` : ''}
              </p>
              {doc.locator && (
                <p className="mt-1 text-[11px] text-ink-500">
                  <span className="font-medium">Locator: </span>
                  {doc.locator}
                </p>
              )}
              <a
                href={doc.url}
                target="_blank"
                rel="noreferrer noopener"
                className="mt-1 block break-all text-[11px] text-sky-700 underline hover:text-sky-900"
              >
                {doc.url}
              </a>
            </li>
          ))}
        </ul>
      )}
    </Page>
  );
}
