import { useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AuthorityBadge,
  Card,
  CitedText,
  EmptyNote,
  MetricTile,
  RunStatusBadge,
  StatusBadge,
  ghostButtonClass,
} from './ui';
import { STATUS_LABEL, compact, formatDate, formatDateTime } from '../lib/format';

const STATUS_ORDER = ['applicable', 'conditional', 'not_established', 'not_applicable'];

/* ------------------------------------------------------------------ */
function FindingCard({
  finding,
  onCitation,
}: {
  finding: any;
  onCitation: (ref: string) => void;
}) {
  const [open, setOpen] = useState(finding.status === 'applicable');

  return (
    <li className="rounded-xl border border-ink-200 bg-white shadow-sm">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-start gap-3 px-4 py-3 text-left"
      >
        <span className="mt-0.5"><StatusBadge status={finding.status} /></span>
        <span className="min-w-0 flex-1">
          <span className="block text-sm font-semibold text-ink-900">
            {finding.actName}
            {finding.sectionRef && (
              <span className="ml-1.5 font-normal text-ink-600">· {finding.sectionRef}</span>
            )}
            {finding.ruleRef && !finding.sectionRef && (
              <span className="ml-1.5 font-normal text-ink-600">· {finding.ruleRef}</span>
            )}
          </span>
          {finding.companyFactor && (
            <span className="mt-0.5 block text-xs text-ink-600">{finding.companyFactor}</span>
          )}
        </span>
        <span className="shrink-0 text-xs text-ink-400">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="space-y-3 border-t border-ink-100 px-4 py-3">
          {finding.conflictNote && (
            <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-900">
              <strong className="font-semibold">Conflicting sources: </strong>
              {typeof finding.conflictNote === 'string'
                ? finding.conflictNote
                : finding.conflictNote.explanation ?? JSON.stringify(finding.conflictNote)}
            </p>
          )}

          <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
            {[
              ['Reason', finding.reason],
              ['Threshold', finding.thresholdText],
              ['Compliance requirement', finding.complianceRequirement],
              ['Due date', finding.dueDateText],
              ['Effective date', finding.effectiveDate ? formatDate(finding.effectiveDate) : null],
              ['Decided by', finding.decidedBy === 'rules_engine' ? 'Deterministic rules engine' : finding.decidedBy],
            ]
              .filter(([, value]) => Boolean(value))
              .map(([label, value]: any) => (
                <div key={label} className={label === 'Compliance requirement' ? 'sm:col-span-2' : ''}>
                  <dt className="text-[11px] font-medium uppercase tracking-wide text-ink-500">
                    {label}
                  </dt>
                  <dd className="mt-0.5 text-sm leading-relaxed text-ink-800">{value}</dd>
                </div>
              ))}
          </dl>

          {/*
            Statutory text and AI interpretation are kept in two visually
            distinct blocks on purpose: the brief requires that a reader
            can always tell the law from the model's reading of it.
          */}
          {finding.statutoryText && (
            <div className="rounded-lg border-l-4 border-sky-400 bg-sky-50/60 px-3 py-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-sky-900">
                Statutory requirement (from the cited source)
              </p>
              <p className="mt-1 text-sm leading-relaxed text-ink-800">{finding.statutoryText}</p>
            </div>
          )}
          {finding.aiInterpretation && (
            <div className="rounded-lg border-l-4 border-violet-300 bg-violet-50/60 px-3 py-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-violet-900">
                AI interpretation — not a statement of law
              </p>
              <p className="mt-1 text-sm leading-relaxed text-ink-800">
                {finding.aiInterpretation}
              </p>
            </div>
          )}

          {finding.missingInformation?.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-900">
                Missing information
              </p>
              <ul className="mt-1 space-y-0.5">
                {finding.missingInformation.map((item: string) => (
                  <li key={item} className="text-sm text-amber-900">
                    · {item}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            <span className="text-[11px] font-medium uppercase tracking-wide text-ink-500">
              Evidence
            </span>
            {(finding.citations ?? []).length === 0 ? (
              <span className="text-xs text-rose-700">none — reported without a source</span>
            ) : (
              finding.citations.map((ref: string) => (
                <button
                  key={ref}
                  onClick={() => onCitation(ref)}
                  className="rounded border border-sky-300 bg-sky-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-sky-800 hover:bg-sky-100"
                >
                  {ref}
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </li>
  );
}

/* ------------------------------------------------------------------ */
export default function RunView({ run }: { run: any }) {
  const [filter, setFilter] = useState<string>('all');
  const [activeRef, setActiveRef] = useState<string | null>(null);
  const evidenceRef = useRef<HTMLDivElement>(null);

  const evidenceByRef = useMemo(() => {
    const map = new Map<string, any>();
    for (const chunk of run.evidence ?? []) map.set(chunk.ref, chunk);
    return map;
  }, [run.evidence]);

  const jumpTo = (ref: string) => {
    setActiveRef(ref);
    evidenceRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const findings: any[] = run.findings ?? [];
  const visible =
    filter === 'all' ? findings : findings.filter((f) => f.status === filter);

  const sorted = [...visible].sort(
    (a, b) => STATUS_ORDER.indexOf(a.status) - STATUS_ORDER.indexOf(b.status),
  );

  const claims: any[] = run.summary?.claims ?? [];
  const unsupported = claims.filter((c) => !c.isSupported);
  const counts = run.counts ?? {};

  return (
    <div className="space-y-6">
      {/* ---- header ---- */}
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <RunStatusBadge status={run.status} />
              <span className="text-xs text-ink-500">{formatDateTime(run.createdAt)}</span>
            </div>
            <p className="mt-2 text-base font-medium leading-snug text-ink-900">{run.query}</p>
            {run.companySnapshot?.name && (
              <p className="mt-1 text-xs text-ink-600">
                Context: {run.companySnapshot.name}
                {run.companySnapshot.company_type ? ` · ${run.companySnapshot.company_type}` : ''}
              </p>
            )}
          </div>
          <div className="flex shrink-0 gap-2">
            <Link className={ghostButtonClass} to={`/sources/${run.id}`}>
              Source viewer
            </Link>
          </div>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 border-t border-ink-100 pt-3 sm:grid-cols-4 lg:grid-cols-6">
          {[
            ['Sources', compact((run.sources ?? []).length)],
            ['Official', compact(counts.officialSources ?? 0)],
            ['Evidence', compact((run.evidence ?? []).length)],
            ['Findings', compact(findings.length)],
            ['Latency', run.latencyMs ? `${compact(run.latencyMs)} ms` : '—'],
            ['Cost', `$${Number(run.costUsd ?? 0).toFixed(5)}`],
          ].map(([label, value]: any) => (
            <div key={label}>
              <dt className="text-[11px] uppercase tracking-wide text-ink-500">{label}</dt>
              <dd className="text-sm font-semibold tabular-nums text-ink-900">{value}</dd>
            </div>
          ))}
        </dl>

        <p className="mt-3 text-[11px] text-ink-500">
          Providers: {run.llmProvider || '—'} (LLM) · {run.searchProvider || '—'} (search)
        </p>
      </Card>

      {/* ---- out of scope / insufficient terminal states ---- */}
      {run.status === 'out_of_scope' && (
        <Card title="Outside the scope of this system">
          <p className="text-sm leading-relaxed text-ink-700">
            {run.executiveSummary ??
              run.summary?.executiveSummary ??
              'The question was classified as outside Indian corporate and allied compliance law, so no legal research was performed. Nothing was generated, which is the intended behaviour: an answer here would have been invention rather than research.'}
          </p>
        </Card>
      )}

      {run.status === 'insufficient_evidence' && (
        <Card title="Insufficient evidence">
          <p className="text-sm leading-relaxed text-ink-700">
            {run.executiveSummary ??
              run.summary?.executiveSummary ??
              'Retrieval did not return enough verified official material to answer safely, so no applicability conclusion was produced.'}
          </p>
        </Card>
      )}

      {/* ---- warnings ---- */}
      {(run.warnings ?? []).length > 0 && (
        <Card title={`Reliability warnings (${run.warnings.length})`}>
          <ul className="space-y-1.5">
            {run.warnings.map((warning: string, index: number) => (
              <li key={index} className="flex gap-2 text-sm leading-relaxed text-amber-900">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                {warning}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* ---- executive summary ---- */}
      {(run.executiveSummary || run.summary?.executiveSummary) && (
        <Card title="Executive summary" subtitle="Written for a business reader">
          <p className="text-sm leading-relaxed text-ink-800">
            {run.executiveSummary ?? run.summary?.executiveSummary}
          </p>
        </Card>
      )}

      {/* ---- claims ---- */}
      {claims.length > 0 && (
        <Card
          title="Summary claims"
          subtitle={
            unsupported.length === 0
              ? `${claims.length} claims, every one traced to cited evidence`
              : `${unsupported.length} of ${claims.length} claims failed the support check`
          }
        >
          <ul className="space-y-2">
            {claims.map((claim: any) => (
              <li
                key={claim.id ?? claim.text}
                className={`rounded-lg border px-3 py-2 ${
                  claim.isSupported
                    ? 'border-ink-200 bg-white'
                    : 'border-rose-200 bg-rose-50'
                }`}
              >
                <CitedText
                  text={claim.text}
                  onSelect={jumpTo}
                  className="text-sm leading-relaxed text-ink-800"
                />
                <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[11px] text-ink-500">
                  <span className="rounded bg-ink-100 px-1.5 py-0.5 font-medium uppercase tracking-wide">
                    {claim.claimKind}
                  </span>
                  <span>support {Number(claim.supportScore ?? 0).toFixed(2)}</span>
                  {!claim.isSupported && (
                    <span className="font-medium text-rose-700">
                      flagged: {claim.flaggedReason ?? 'unsupported'}
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* ---- findings ---- */}
      <section>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <h2 className="mr-2 text-sm font-semibold text-ink-900">
            Applicability analysis
          </h2>
          {[
            ['all', `All (${findings.length})`],
            ['applicable', `${STATUS_LABEL.applicable} (${counts.applicable ?? 0})`],
            ['conditional', `${STATUS_LABEL.conditional} (${counts.conditional ?? 0})`],
            ['not_established', `${STATUS_LABEL.not_established} (${counts.notEstablished ?? 0})`],
            ['not_applicable', `${STATUS_LABEL.not_applicable} (${counts.notApplicable ?? 0})`],
          ].map(([value, label]) => (
            <button
              key={value}
              onClick={() => setFilter(value)}
              className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                filter === value
                  ? 'bg-ink-900 text-white'
                  : 'bg-white text-ink-600 ring-1 ring-inset ring-ink-200 hover:bg-ink-50'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {sorted.length === 0 ? (
          <EmptyNote>No findings in this category.</EmptyNote>
        ) : (
          <ul className="space-y-2">
            {sorted.map((finding) => (
              <FindingCard key={finding.id ?? finding.actName + finding.sectionRef} finding={finding} onCitation={jumpTo} />
            ))}
          </ul>
        )}
      </section>

      {/* ---- missing information + uncertainty ---- */}
      <div className="grid gap-6 lg:grid-cols-2">
        {(run.missingInformation ?? run.summary?.missingInformation ?? []).length > 0 && (
          <Card title="Information the agent did not have">
            <ul className="space-y-1.5">
              {(run.missingInformation ?? run.summary?.missingInformation).map((item: string) => (
                <li key={item} className="flex gap-2 text-sm text-ink-700">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                  {item}
                </li>
              ))}
            </ul>
          </Card>
        )}
        {(run.uncertaintyNotes ?? run.summary?.uncertaintyNotes ?? []).length > 0 && (
          <Card title="Uncertainty notes">
            <ul className="space-y-1.5">
              {(run.uncertaintyNotes ?? run.summary?.uncertaintyNotes).map((item: string) => (
                <li key={item} className="flex gap-2 text-sm text-ink-700">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-violet-400" />
                  {item}
                </li>
              ))}
            </ul>
          </Card>
        )}
      </div>

      {/* ---- evidence ---- */}
      <div ref={evidenceRef}>
        <Card
          title={`Retrieved evidence (${(run.evidence ?? []).length})`}
          subtitle="Every chunk the answer is allowed to rely on, with its verification result"
        >
          {(run.evidence ?? []).length === 0 ? (
            <EmptyNote>No evidence was retrieved for this run.</EmptyNote>
          ) : (
            <ul className="space-y-2">
              {run.evidence.map((chunk: any) => (
                <li
                  key={chunk.ref}
                  id={`evidence-${chunk.ref}`}
                  className={`rounded-lg border px-3 py-2.5 transition ${
                    activeRef === chunk.ref
                      ? 'border-sky-400 bg-sky-50/70 ring-2 ring-sky-200'
                      : 'border-ink-200 bg-white'
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded border border-sky-300 bg-sky-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-sky-800">
                      {chunk.ref}
                    </span>
                    {chunk.source && <AuthorityBadge tier={chunk.source.authorityTier} />}
                    <span
                      className={`text-[11px] font-medium ${
                        chunk.sectionVerified ? 'text-emerald-700' : 'text-rose-700'
                      }`}
                    >
                      {chunk.sectionVerified ? 'Section verified' : 'Section not verified'}
                    </span>
                    {chunk.source?.isStale && (
                      <span className="rounded bg-orange-100 px-1.5 py-0.5 text-[11px] font-medium text-orange-900">
                        Possibly outdated
                      </span>
                    )}
                    <span className="ml-auto text-[11px] tabular-nums text-ink-500">
                      score {Number(chunk.retrievalScore ?? 0).toFixed(3)}
                    </span>
                  </div>

                  <p className="mt-1.5 text-xs font-medium text-ink-800">
                    {chunk.actName ?? chunk.source?.title ?? 'Untitled source'}
                    {chunk.sectionRef && <span className="text-ink-600"> · {chunk.sectionRef}</span>}
                  </p>
                  <p className="mt-1.5 excerpt text-ink-700">{chunk.text}</p>

                  {chunk.verificationNote && (
                    <p className="mt-1.5 text-[11px] text-ink-500">{chunk.verificationNote}</p>
                  )}
                  {chunk.source && (
                    <p className="mt-1.5 truncate text-[11px] text-ink-500">
                      <a
                        href={chunk.source.url}
                        target="_blank"
                        rel="noreferrer noopener"
                        className="underline hover:text-ink-800"
                      >
                        {chunk.source.url}
                      </a>
                      {' · retrieved '}
                      {formatDate(chunk.source.retrievedAt)}
                      {chunk.source.effectiveDate
                        ? ` · effective ${formatDate(chunk.source.effectiveDate)}`
                        : ''}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      {/* ---- trace ---- */}
      {(run.trace ?? []).length > 0 && (
        <Card title="Agent trace" subtitle="One row per node in the multi-agent workflow">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-ink-200 text-[11px] uppercase tracking-wide text-ink-500">
                  <th className="py-1.5 pr-4 font-medium">Node</th>
                  <th className="py-1.5 pr-4 font-medium">Duration</th>
                  <th className="py-1.5 pr-4 font-medium">Prompt tokens</th>
                  <th className="py-1.5 pr-4 font-medium">Completion</th>
                  <th className="py-1.5 font-medium">Detail</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-100">
                {run.trace.map((node: any, index: number) => (
                  <tr key={index}>
                    <td className="py-1.5 pr-4 font-mono font-medium text-ink-900">{node.node}</td>
                    <td className="py-1.5 pr-4 tabular-nums text-ink-700">{node.duration_ms} ms</td>
                    <td className="py-1.5 pr-4 tabular-nums text-ink-700">{compact(node.prompt_tokens)}</td>
                    <td className="py-1.5 pr-4 tabular-nums text-ink-700">{compact(node.completion_tokens)}</td>
                    <td className="py-1.5 text-ink-600">
                      {Object.entries(node.detail ?? {})
                        .map(([key, value]) => `${key}=${Array.isArray(value) ? value.length : value}`)
                        .join('  ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
