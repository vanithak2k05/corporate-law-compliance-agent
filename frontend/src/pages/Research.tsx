import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../lib/api';
import Page from '../components/Page';
import RunView from '../components/RunView';
import { Card, ErrorNote, Spinner, buttonClass, inputClass } from '../components/ui';

/**
 * The six scenarios the brief asks to be demonstrated. Offering them as
 * one-click prompts means a reviewer can reproduce each one without
 * having to guess the phrasing.
 */
const SCENARIOS = [
  {
    label: 'Company-specific applicability',
    query:
      'Which corporate acts and compliance requirements apply to our company based on our profile?',
  },
  {
    label: 'Threshold-based applicability',
    query: 'Is CSR under Section 135 of the Companies Act 2013 applicable to us?',
  },
  {
    label: 'Recent amendments',
    query:
      'What is the current paid-up capital and turnover threshold for a small company after the 2022 amendment?',
  },
  {
    label: 'Insufficient information',
    query: 'Do we need to appoint an internal auditor?',
  },
  {
    label: 'Unsupported legal question',
    query: 'What is the punishment for murder under the Indian Penal Code?',
  },
  {
    label: 'Conflicting sources',
    query: 'What are the small company thresholds under Section 2(85) of the Companies Act 2013?',
  },
];

type Turn =
  | { kind: 'question'; text: string }
  | { kind: 'answer'; run: any }
  | { kind: 'error'; text: string };

export default function Research() {
  const [params] = useSearchParams();
  const [companies, setCompanies] = useState<any[]>([]);
  const [companyId, setCompanyId] = useState<string>(params.get('company') ?? '');
  const [query, setQuery] = useState('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api
      .listCompanies()
      .then((list) => {
        setCompanies(list);
        // Default to the first saved profile so the example scenario in
        // the brief works without a configuration step.
        if (!companyId && list.length > 0) setCompanyId(list[0].id);
      })
      .catch((e) => setError(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' });
  }, [turns, busy]);

  const ask = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    setQuery('');
    setError(null);
    setTurns((prev) => [...prev, { kind: 'question', text: trimmed }]);
    setBusy(true);
    try {
      const run = await api.research({
        query: trimmed,
        companyId: companyId || undefined,
      });
      setTurns((prev) => [...prev, { kind: 'answer', run }]);
    } catch (e: any) {
      setTurns((prev) => [...prev, { kind: 'error', text: e.message }]);
    } finally {
      setBusy(false);
    }
  };

  const selected = companies.find((c) => c.id === companyId);

  return (
    <Page
      title="AI Legal Research"
      description="Ask in plain English. The question is routed through query understanding, legal research, source verification, applicability analysis and summary generation, and the answer is assembled only from verified retrieved evidence."
    >
      {error && <div className="mb-4"><ErrorNote error={error} /></div>}

      <Card className="mb-6">
        <div className="flex flex-wrap items-end gap-3">
          <label className="min-w-[14rem] flex-1">
            <span className="text-xs font-medium text-ink-700">Company context</span>
            <select
              className={inputClass}
              value={companyId}
              onChange={(e) => setCompanyId(e.target.value)}
            >
              <option value="">No profile — general question</option>
              {companies.map((company) => (
                <option key={company.id} value={company.id}>
                  {company.name}
                </option>
              ))}
            </select>
          </label>
          {selected && (
            <p className="pb-2 text-xs text-ink-600">
              Turnover {selected.turnoverInrCr ?? '—'} Cr · paid-up{' '}
              {selected.paidUpCapitalInrCr ?? '—'} Cr · {selected.employeeCount ?? '—'} employees
            </p>
          )}
        </div>

        <div className="mt-4 border-t border-ink-100 pt-3">
          <p className="mb-2 text-[11px] font-medium uppercase tracking-wide text-ink-500">
            Demonstration scenarios
          </p>
          <div className="flex flex-wrap gap-1.5">
            {SCENARIOS.map((scenario) => (
              <button
                key={scenario.label}
                disabled={busy}
                onClick={() => ask(scenario.query)}
                title={scenario.query}
                className="rounded-full bg-white px-3 py-1 text-xs font-medium text-ink-700 ring-1 ring-inset ring-ink-200 transition hover:bg-ink-50 disabled:opacity-50"
              >
                {scenario.label}
              </button>
            ))}
          </div>
        </div>
      </Card>

      <div className="space-y-6">
        {turns.map((turn, index) => {
          if (turn.kind === 'question') {
            return (
              <div key={index} className="flex justify-end">
                <p className="max-w-2xl rounded-2xl rounded-br-sm bg-ink-900 px-4 py-2.5 text-sm text-white">
                  {turn.text}
                </p>
              </div>
            );
          }
          if (turn.kind === 'error') {
            return <ErrorNote key={index} error={turn.text} />;
          }
          return <RunView key={index} run={turn.run} />;
        })}

        {busy && (
          <Card>
            <Spinner label="Running the multi-agent workflow — searching, verifying sources, then analysing applicability…" />
          </Card>
        )}
        <div ref={bottom} />
      </div>

      <form
        className="sticky bottom-0 mt-6 flex items-end gap-2 border-t border-ink-200 bg-ink-50/95 py-4 backdrop-blur"
        onSubmit={(event) => {
          event.preventDefault();
          ask(query);
        }}
      >
        <textarea
          rows={2}
          className={inputClass}
          value={query}
          placeholder="e.g. Which compliance requirements apply to a private limited manufacturer with ₹25 Cr turnover and 150 employees?"
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault();
              ask(query);
            }
          }}
        />
        <button className={buttonClass} disabled={busy || !query.trim()}>
          {busy ? 'Researching…' : 'Ask'}
        </button>
      </form>
    </Page>
  );
}
