import { NavLink, Navigate, Route, Routes } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { api } from './lib/api';
import Dashboard from './pages/Dashboard';
import CompanyProfile from './pages/CompanyProfile';
import Research from './pages/Research';
import ResearchResults from './pages/ResearchResults';
import SourceViewer from './pages/SourceViewer';
import EvaluationDashboard from './pages/EvaluationDashboard';

const NAV = [
  { to: '/dashboard', label: 'Dashboard', hint: 'Activity and coverage' },
  { to: '/company', label: 'Company Profile', hint: 'Query context' },
  { to: '/research', label: 'AI Legal Research', hint: 'Ask a question' },
  { to: '/results', label: 'Research Results', hint: 'Past runs' },
  { to: '/sources', label: 'Source Viewer', hint: 'Statutory index' },
  { to: '/evaluation', label: 'Evaluation', hint: 'Benchmark metrics' },
];

/**
 * The provider strip is deliberately always visible. A reviewer needs to
 * know at a glance whether an answer came from live web search and a live
 * LLM or from the deterministic offline path, because that changes how
 * much the citations are worth.
 */
function ProviderStrip() {
  const [config, setConfig] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.config().then(setConfig).catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="rounded-lg bg-rose-900/40 px-3 py-2 text-[11px] text-rose-100">
        Agent service unreachable
      </div>
    );
  }
  if (!config) return <div className="h-14" />;

  // /api/health/config proxies the agent's own /config verbatim.
  const rows: [string, string][] = [
    ['Engine', config.workflow_engine ?? '—'],
    ['LLM', config.llm_provider ?? '—'],
    ['Search', config.search_provider ?? '—'],
    ['Vector', config.vector_backend ?? '—'],
  ];
  const reasons = [
    config.llm_fallback_reason,
    config.search_fallback_reason,
    config.vector_fallback_reason,
  ].filter(Boolean);

  return (
    <div className="rounded-lg bg-ink-950/60 px-3 py-2.5">
      <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-ink-400">
        Runtime
      </p>
      <dl className="space-y-1">
        {rows.map(([key, value]) => (
          <div key={key} className="flex items-baseline justify-between gap-2">
            <dt className="text-[11px] text-ink-400">{key}</dt>
            <dd className="font-mono text-[11px] font-medium text-ink-100">{value}</dd>
          </div>
        ))}
      </dl>
      {reasons.length > 0 && (
        <p className="mt-2 border-t border-ink-800 pt-2 text-[10px] leading-snug text-amber-300">
          {reasons.join(' · ')}
        </p>
      )}
    </div>
  );
}

export default function App() {
  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col bg-ink-900 px-4 py-5 text-ink-100">
        <div className="px-2">
          <p className="text-[11px] font-semibold uppercase tracking-widest text-ink-400">
            Impactree
          </p>
          <h1 className="mt-1 text-base font-semibold leading-tight text-white">
            Corporate Law
            <br />
            Compliance Intelligence
          </h1>
        </div>

        <nav className="mt-6 flex-1 space-y-0.5">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `block rounded-lg px-3 py-2 transition ${
                  isActive ? 'bg-ink-700 text-white' : 'text-ink-300 hover:bg-ink-800 hover:text-white'
                }`
              }
            >
              <span className="block text-sm font-medium">{item.label}</span>
              <span className="block text-[11px] text-ink-400">{item.hint}</span>
            </NavLink>
          ))}
        </nav>

        <ProviderStrip />
      </aside>

      <main className="min-w-0 flex-1">
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/company" element={<CompanyProfile />} />
          <Route path="/research" element={<Research />} />
          <Route path="/results" element={<ResearchResults />} />
          <Route path="/results/:id" element={<ResearchResults />} />
          <Route path="/sources" element={<SourceViewer />} />
          <Route path="/sources/:runId" element={<SourceViewer />} />
          <Route path="/evaluation" element={<EvaluationDashboard />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </main>
    </div>
  );
}
