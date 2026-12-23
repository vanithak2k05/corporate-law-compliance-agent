import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../lib/api';
import Page from '../components/Page';
import {
  Card,
  ErrorNote,
  Field,
  Spinner,
  buttonClass,
  ghostButtonClass,
  inputClass,
} from '../components/ui';
import { COMPANY_TYPE_LABEL, crore, compact } from '../lib/format';

const NUMERIC_FIELDS = [
  ['turnoverInrCr', 'Turnover (₹ crore)', 'Drives CSR, internal audit, CARO and MSME duties'],
  ['paidUpCapitalInrCr', 'Paid-up capital (₹ crore)', 'Drives small-company status and audit committee'],
  ['netWorthInrCr', 'Net worth (₹ crore)', 'Drives CSR and Ind AS'],
  ['netProfitInrCr', 'Net profit (₹ crore)', 'Drives the CSR spend obligation'],
  ['borrowingsInrCr', 'Borrowings (₹ crore)', 'Drives internal audit and audit committee'],
  ['depositsInrCr', 'Public deposits (₹ crore)', 'Drives internal audit'],
] as const;

const COUNT_FIELDS = [
  ['employeeCount', 'Total employees', 'Factories Act, POSH, EPF, ESI, Gratuity'],
  ['womenEmployeeCount', 'Women employees', 'Maternity Benefit, creche facility'],
  ['contractWorkerCount', 'Contract workers', 'Contract Labour (R&A) Act'],
] as const;

const FLAG_FIELDS = [
  ['isListed', 'Shares listed on a stock exchange'],
  ['hasSubsidiary', 'Has one or more subsidiaries'],
  ['isSubsidiary', 'Is itself a subsidiary of another company'],
  ['hasForeignInvestment', 'Has received foreign investment (FDI)'],
  ['usesPowerInMfg', 'Uses power in a manufacturing process'],
] as const;

const EMPTY = {
  name: '',
  cin: '',
  companyType: 'private_limited',
  industry: '',
  state: '',
  incorporationDate: '',
  financialYearEnd: '03-31',
  notes: '',
};

/**
 * A blank numeric input means "not supplied", which the rules engine must
 * see as unknown — never as zero. So empty strings are dropped from the
 * payload entirely rather than coerced.
 */
function toPayload(form: Record<string, any>) {
  const payload: Record<string, any> = {};
  for (const [key, value] of Object.entries(form)) {
    if (value === '' || value === null || value === undefined) continue;
    payload[key] = value;
  }
  return payload;
}

export default function CompanyProfile() {
  const navigate = useNavigate();
  const [companies, setCompanies] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [form, setForm] = useState<Record<string, any>>({ ...EMPTY });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const reload = async (keepId?: string) => {
    const list = await api.listCompanies();
    setCompanies(list);
    if (keepId) setSelectedId(keepId);
    setLoading(false);
  };

  useEffect(() => {
    reload().catch((e) => {
      setError(e.message);
      setLoading(false);
    });
  }, []);

  const selected = useMemo(
    () => companies.find((c) => c.id === selectedId) ?? null,
    [companies, selectedId],
  );

  useEffect(() => {
    if (!selected) {
      setForm({ ...EMPTY });
      return;
    }
    const next: Record<string, any> = { ...EMPTY };
    for (const key of Object.keys(selected)) {
      const value = selected[key];
      if (value === null || value === undefined) continue;
      if (key === 'incorporationDate' && typeof value === 'string') {
        next[key] = value.slice(0, 10);
      } else {
        next[key] = value;
      }
    }
    setForm(next);
  }, [selected]);

  const set = (key: string, value: any) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    setNotice(null);
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const payload = toPayload(form);
      const saved = selectedId
        ? await api.updateCompany(selectedId, payload)
        : await api.createCompany(payload);
      await reload(saved.id);
      setNotice(selectedId ? 'Profile updated.' : 'Profile created.');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!selectedId) return;
    setBusy(true);
    try {
      await api.deleteCompany(selectedId);
      setSelectedId('');
      await reload();
      setNotice('Profile deleted.');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <Page title="Company Profile"><Spinner label="Loading profiles…" /></Page>;
  }

  const missing = [...NUMERIC_FIELDS, ...COUNT_FIELDS]
    .filter(([key]) => form[key] === '' || form[key] === undefined)
    .map(([, label]) => label);

  return (
    <Page
      title="Company Profile"
      description="These figures become the query context for every research run. Leave a field blank when you genuinely do not know it — the agent then reports the requirement as conditional and names the missing figure, instead of assuming a zero."
      actions={
        <>
          <select
            className="rounded-lg border border-ink-300 bg-white px-3 py-1.5 text-sm"
            value={selectedId}
            onChange={(event) => {
              setSelectedId(event.target.value);
              setNotice(null);
              setError(null);
            }}
          >
            <option value="">+ New profile</option>
            {companies.map((company) => (
              <option key={company.id} value={company.id}>
                {company.name}
              </option>
            ))}
          </select>
          {selectedId && (
            <button className={ghostButtonClass} onClick={remove} disabled={busy}>
              Delete
            </button>
          )}
        </>
      }
    >
      {error && <div className="mb-4"><ErrorNote error={error} /></div>}
      {notice && (
        <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card title="Identity">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <Field label="Company name">
                  <input
                    className={inputClass}
                    value={form.name ?? ''}
                    onChange={(e) => set('name', e.target.value)}
                    placeholder="Acme Manufacturing Private Limited"
                  />
                </Field>
              </div>
              <Field label="Company type" hint="Decides which provisions can bind this entity at all">
                <select
                  className={inputClass}
                  value={form.companyType}
                  onChange={(e) => set('companyType', e.target.value)}
                >
                  {Object.entries(COMPANY_TYPE_LABEL).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="CIN">
                <input
                  className={inputClass}
                  value={form.cin ?? ''}
                  onChange={(e) => set('cin', e.target.value)}
                  placeholder="U27100TN2015PTC012345"
                />
              </Field>
              <Field label="Industry">
                <input
                  className={inputClass}
                  value={form.industry ?? ''}
                  onChange={(e) => set('industry', e.target.value)}
                  placeholder="Manufacturing"
                />
              </Field>
              <Field label="State" hint="State rules govern Factories Act registration">
                <input
                  className={inputClass}
                  value={form.state ?? ''}
                  onChange={(e) => set('state', e.target.value)}
                  placeholder="Tamil Nadu"
                />
              </Field>
              <Field label="Incorporation date">
                <input
                  type="date"
                  className={inputClass}
                  value={form.incorporationDate ?? ''}
                  onChange={(e) => set('incorporationDate', e.target.value)}
                />
              </Field>
              <Field label="Financial year end" hint="MM-DD">
                <input
                  className={inputClass}
                  value={form.financialYearEnd ?? ''}
                  onChange={(e) => set('financialYearEnd', e.target.value)}
                  placeholder="03-31"
                />
              </Field>
            </div>
          </Card>

          <Card title="Financial thresholds" subtitle="All amounts in ₹ crore">
            <div className="grid gap-4 sm:grid-cols-2">
              {NUMERIC_FIELDS.map(([key, label, hint]) => (
                <Field key={key} label={label} hint={hint}>
                  <input
                    type="number"
                    step="0.01"
                    className={inputClass}
                    value={form[key] ?? ''}
                    onChange={(e) =>
                      set(key, e.target.value === '' ? '' : Number(e.target.value))
                    }
                    placeholder="not supplied"
                  />
                </Field>
              ))}
            </div>
          </Card>

          <Card title="Headcount">
            <div className="grid gap-4 sm:grid-cols-3">
              {COUNT_FIELDS.map(([key, label, hint]) => (
                <Field key={key} label={label} hint={hint}>
                  <input
                    type="number"
                    className={inputClass}
                    value={form[key] ?? ''}
                    onChange={(e) =>
                      set(key, e.target.value === '' ? '' : Number(e.target.value))
                    }
                    placeholder="not supplied"
                  />
                </Field>
              ))}
            </div>
          </Card>

          <Card title="Structural facts">
            <div className="space-y-2.5">
              {FLAG_FIELDS.map(([key, label]) => (
                <label key={key} className="flex items-start gap-2.5">
                  <input
                    type="checkbox"
                    className="mt-0.5 h-4 w-4 rounded border-ink-300 text-ink-900 focus:ring-ink-900/20"
                    checked={Boolean(form[key])}
                    onChange={(e) => set(key, e.target.checked)}
                  />
                  <span className="text-sm text-ink-800">{label}</span>
                </label>
              ))}
            </div>
            <p className="mt-3 text-[11px] leading-relaxed text-ink-500">
              An unticked box is treated as a stated "no". If a fact is genuinely unknown,
              say so in the notes below and the finding will be reported as conditional.
            </p>
            <div className="mt-4">
              <Field label="Notes">
                <textarea
                  rows={3}
                  className={inputClass}
                  value={form.notes ?? ''}
                  onChange={(e) => set('notes', e.target.value)}
                  placeholder="Anything a reviewer should know about these figures."
                />
              </Field>
            </div>
          </Card>

          <div className="flex items-center gap-3">
            <button className={buttonClass} onClick={save} disabled={busy || !form.name}>
              {busy ? 'Saving…' : selectedId ? 'Save changes' : 'Create profile'}
            </button>
            {selectedId && (
              <button
                className={ghostButtonClass}
                onClick={() => navigate(`/research?company=${selectedId}`)}
              >
                Research with this profile →
              </button>
            )}
          </div>
        </div>

        <div className="space-y-6">
          <Card title="Query context preview" subtitle="What the agent will receive">
            <dl className="space-y-2 text-sm">
              {[
                ['Entity type', COMPANY_TYPE_LABEL[form.companyType] ?? form.companyType],
                ['Turnover', crore(form.turnoverInrCr === '' ? null : form.turnoverInrCr)],
                ['Paid-up capital', crore(form.paidUpCapitalInrCr === '' ? null : form.paidUpCapitalInrCr)],
                ['Net worth', crore(form.netWorthInrCr === '' ? null : form.netWorthInrCr)],
                ['Net profit', crore(form.netProfitInrCr === '' ? null : form.netProfitInrCr)],
                ['Employees', form.employeeCount === '' ? 'not provided' : compact(form.employeeCount)],
                ['Contract workers', form.contractWorkerCount === '' ? 'not provided' : compact(form.contractWorkerCount)],
              ].map(([label, value]: any) => (
                <div key={label} className="flex items-baseline justify-between gap-3 border-b border-ink-100 pb-1.5">
                  <dt className="text-xs text-ink-600">{label}</dt>
                  <dd className="text-right text-xs font-medium text-ink-900">{value}</dd>
                </div>
              ))}
            </dl>
          </Card>

          {missing.length > 0 && (
            <Card title="Figures not supplied" subtitle="These will produce conditional findings">
              <ul className="space-y-1.5">
                {missing.map((label) => (
                  <li key={label} className="flex gap-2 text-xs text-amber-900">
                    <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                    {label}
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </Page>
  );
}
