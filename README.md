# AI-Powered Corporate Law Research & Compliance Intelligence Agent

An agentic platform that tells an Indian company **which corporate, securities and
labour obligations actually apply to it**, decided from its own profile (entity type,
turnover, paid-up capital, net worth, headcount, subsidiary status …) and answered
from dynamically retrieved authoritative sources, with a citation on every claim.

> Built as an assignment submission for Impactree. It is an independent prototype,
> not an official Impactree product, and it is decision support rather than legal
> advice — see [Known limitations](#14-known-limitations).

The design goal is not fluency. It is **traceability**: every number in an answer
can be traced to a retrieved passage, every applicability decision is arithmetic
performed in code rather than a judgement made by a language model, and a question
the evidence cannot settle comes back as *"not established, and here is what is
missing"* rather than a confident guess.

---

## Table of contents

1. [What it does](#1-what-it-does)
2. [Architecture](#2-architecture)
3. [The multi-agent workflow](#3-the-multi-agent-workflow)
4. [How hallucination is prevented](#4-how-hallucination-is-prevented)
5. [Quick start](#5-quick-start)
6. [Configuration](#6-configuration)
7. [The six demonstration scenarios](#7-the-six-demonstration-scenarios)
8. [Evaluation](#8-evaluation)
9. [UI screens](#9-ui-screens)
10. [API reference](#10-api-reference)
11. [Database schema](#11-database-schema)
12. [Repository layout](#12-repository-layout)
13. [Testing](#13-testing)
14. [Known limitations](#14-known-limitations)

---

## 1. What it does

Given this profile —

> Private limited manufacturing company, turnover ₹25 crore, 150 employees,
> paid-up capital ₹5 crore, holding company and itself a subsidiary, uses power
> in manufacturing, Tamil Nadu

— and the question *"Which corporate acts and compliance requirements apply to us?"*,
the system returns **26 findings: 14 applicable, 1 conditional, 11 not applicable**,
each with the act, section, the company attribute that decided it, the statutory
threshold, the compliance action, the effective date and the evidence it rests on.

A concrete row from that run:

| Field | Value |
|---|---|
| Act | Contract Labour (Regulation and Abolition) Act, 1970 |
| Section | Section 1(4) |
| Status | **Applicable** |
| Company factor | `contract_worker_count = 25` |
| Reason | Threshold met: number of contract workmen = 25 satisfies '20 or more contract workmen'. |
| Threshold | Twenty or more contract workmen on any day in the preceding twelve months (raised to fifty in some States by notification). |
| Requirement | The principal employer must register in Form I, ensure every contractor holds a valid licence, maintain Register of Contractors in Form XII, and file the annual return in Form XXV. |
| Effective date | 1971-02-10 |
| Citations | `[E15]`, `[E34]` → labour.gov.in, official, section verified |

And the one that was *not* decided:

| Field | Value |
|---|---|
| Act | Foreign Exchange Management Act, 1999 |
| Status | **Conditional** |
| Company factor | `has_foreign_investment = not provided` |
| Reason | Applicability cannot be established from the profile supplied. *has received foreign investment* was not provided, so 'company has received foreign investment' could not be tested. Supply the missing figure(s) to resolve this to a definite answer. |
| Threshold | Any Indian company that has received foreign direct investment or holds foreign assets or liabilities. No monetary threshold. |
| Missing information | `has received foreign investment` |
| Citations | `[E12]` → rbi.org.in, official, section verified |

That last row is the point of the whole system. The model was not asked to guess.

---

## 2. Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  Browser                                                             │
│  React 18 + Tailwind + React Router (nginx in production)            │
│  Dashboard · Company Profile · AI Legal Research · Research Results  │
│  Source Viewer · Evaluation Dashboard                                │
└───────────────────────────────┬──────────────────────────────────────┘
                                │  /api/*  (same origin, proxied by nginx)
┌───────────────────────────────▼──────────────────────────────────────┐
│  NestJS 10 backend — :3001                                           │
│  • Company profile CRUD + validation (class-validator)               │
│  • Persists the whole evidence graph in ONE transaction              │
│  • Rebuilds [E#] citation refs on read, so an answer stays auditable │
│  • Swagger at /api/docs                                              │
└──────────┬────────────────────────────────────┬──────────────────────┘
           │ TypeORM (synchronize: false)       │ HTTP
┌──────────▼──────────────┐      ┌──────────────▼──────────────────────┐
│  PostgreSQL 16          │      │  FastAPI agent service — :8001      │
│  9 tables, db/init.sql  │      │  LangGraph StateGraph, 5 agents     │
│  is the only schema     │      │  + rules engine + retrieval         │
│  source of truth        │      │  + verification + evaluation        │
└─────────────────────────┘      └──────────────┬──────────────────────┘
                                                │
                     ┌──────────────────────────┼───────────────────────┐
                     │                          │                       │
              ┌──────▼──────┐          ┌────────▼────────┐    ┌─────────▼────────┐
              │ Web search  │          │ Vector store    │    │ LLM              │
              │ Tavily /    │          │ Chroma / FAISS  │    │ Gemini / OpenAI  │
              │ SerpAPI /   │          │ / in-memory     │    │ / deterministic  │
              │ offline     │          │ hybrid retrieval│    │ offline          │
              └─────────────┘          └─────────────────┘    └──────────────────┘
```

**Why three services rather than two.** The agent service is pure research: it holds
no database connection and no user state, so it can be run, profiled and benchmarked
on its own (`python ../scripts/generate_samples.py` needs nothing but Python). The
NestJS layer owns persistence, validation and the audit trail. That separation is
what makes the evaluation module able to execute 18 end-to-end queries in ~3 seconds
without touching Postgres.

Full detail: **[docs/architecture.md](docs/architecture.md)**.

---

## 3. The multi-agent workflow

Five agents over a shared `TypedDict` state, orchestrated by **LangGraph**
(`StateGraph` with conditional edges). A dependency-free `SequentialWorkflow`
implements identical routing, so the service still runs if LangGraph is absent —
`GET /config` reports which engine is live (`langgraph` or `sequential`).

```
                      ┌──────────────────────┐
                      │ 1. Query Understanding│
                      └──────────┬───────────┘
                    out of scope │ in scope
                 ┌───────────────┴────────────┐
                 ▼                            ▼
        finalize_out_of_scope      ┌─────────────────────┐
        (0 findings, says why)     │ 2. Legal Research   │
                                   │    dynamic search   │
                                   └──────────┬──────────┘
                                              ▼
                                   ┌─────────────────────┐
                                   │ 3. Source Verification│
                                   └──────────┬──────────┘
                      insufficient evidence   │  verified
                 ┌────────────────────────────┴───────────┐
                 ▼                                        ▼
        finalize_insufficient                  ┌─────────────────────┐
        (no conclusion drawn)                  │ 4. Applicability    │
                                               │    tri-state rules  │
                                               └──────────┬──────────┘
                                                          ▼
                                               ┌─────────────────────┐
                                               │ 5. Summary Generation│
                                               │    + claim checking │
                                               └─────────────────────┘
```

| Agent | Responsibility | Can it invent? |
|---|---|---|
| **1. Query Understanding** | Classify intent, extract named acts/sections, decide in-scope vs out-of-scope, build a search plan | No — output is a plan, never a legal statement |
| **2. Legal Research** | Issue dynamic searches against an allowlist of authoritative domains, chunk and index results, retrieve top-k | No — it only fetches |
| **3. Source Verification** | Classify authority tier, verify the cited section appears in the text, detect staleness and conflicts | No — pure checking |
| **4. Applicability Analysis** | Evaluate declarative threshold trees against the profile | **No — this is arithmetic in Python, not a prompt** |
| **5. Summary Generation** | Write the business-readable answer | Yes in principle — which is why every sentence is then gated |

The two terminal nodes matter as much as the five agents. `finalize_out_of_scope`
and `finalize_insufficient` are how the system says *no*.

---

## 4. How hallucination is prevented

Six structural safeguards. "Structural" means they are enforced by code paths, not
by asking the model nicely in a prompt.

### 4.1 Thresholds are arithmetic, never generation

Each corpus entry carries a declarative condition tree:

```json
{
  "entity_scope": ["private_limited", "public_limited", "listed_public"],
  "conditions": { "any": [
    { "field": "turnover_inr_cr",   "op": "gte", "value": 200,
      "label": "turnover >= Rs 200 crore" },
    { "field": "borrowings_inr_cr", "op": "gt",  "value": 100,
      "label": "bank/PFI borrowings > Rs 100 crore" }
  ]}
}
```

`app/rules.py` evaluates it in **tri-state** logic:

| Outcome | Meaning | Reported as |
|---|---|---|
| `Tri.TRUE` | A threshold is met on supplied figures | `applicable` |
| `Tri.FALSE` | No trigger is met on supplied figures | `not_applicable` |
| `Tri.UNKNOWN` | A figure the condition needs was not supplied | `conditional`, naming the missing field |

`Tri` raises `TypeError` on `__bool__`, so `Tri.UNKNOWN` can never be silently
coerced to "false". A missing turnover therefore cannot become "below the
threshold". The model is never asked whether ₹25 crore clears ₹200 crore.

Two refinements that matter for honesty:

- **Entity scope is a hard gate.** A provision binding only public companies is
  `not_applicable` *because the entity is out of scope*, not merely "unsatisfied" —
  and no financial figure is consulted at all.
- **Only relevant unknowns are reported.** In `any[A, all[B, C]]`, if B is false the
  whole branch is false whatever C says, so an unknown C is **not** listed as missing
  information. Telling a user to supply a figure that could not change the answer
  would be a different kind of lie.

### 4.2 Claim-level citation gating

The generated answer is decomposed into self-contained sentences. Each must survive
all of:

1. **Resolvable** — every `[E#]` names a chunk that exists in this run.
2. **Section-verified** — at least one cited chunk had its section number found in
   the retrieved text.
3. **Official source** — a *statutory* claim may not rest on secondary commentary
   alone.
4. **Hard numeric/reference gate** — every number, section, rule and form reference
   in the claim must occur in the cited evidence. A sentence saying "₹200 crore"
   while citing a passage that says "₹1,000 crore" is rejected even if it reads well.
5. **Lexical support** above threshold (0.42 for statutory, ×0.6 for interpretation).

Failures are **flagged and shown in red in the UI**, never silently dropped. Claim
kinds are distinguished: `statutory` (full gate), `interpretation` (same hard gate,
relaxed lexical bar), `procedural` (generated by code from this run's own state, so
nothing to cite).

A subtle fix worth naming: models habitually write `"... CSR. [E1] Next sentence."`,
placing the marker *after* the full stop. Left alone the splitter sees no boundary
and merges two assertions into one claim, which then passes or fails as a unit —
destroying exactly the granularity the check exists for. Trailing markers are
normalised back inside their own sentence first.

### 4.3 Statutory text and AI interpretation are stored separately

`findings.statutory_text` and `findings.ai_interpretation` are **distinct database
columns**, rendered in visually distinct blocks with the interpretation explicitly
labelled *"AI interpretation — not a statement of law"*. The UI cannot blur them
because the data model does not let it.

### 4.4 Source authority is classified, not assumed

`mca.gov.in`, `indiacode.nic.in`, `sebi.gov.in`, `rbi.org.in`, `labour.gov.in`,
`epfindia.gov.in`, `esic.gov.in`, `egazette.gov.in` → **official** (score ≥ 0.90).
`icai.org`, `icsi.edu` → institutional; `taxguru.in`, `cleartax.in` → secondary.
Any other `.gov.in`/`.nic.in` falls back to official at 0.90; everything else is
secondary at 0.20. Live search is **restricted to this allowlist**, so a run cannot
cite a random blog even if it ranks first.

### 4.5 Conflicts are detected and resolved on the record

Two sources only "conflict" if they address the *same provision* — declared
`conflicts_with` metadata, the same act plus the same **base** section number, or an
official-vs-unsectioned-commentary containment of ≥ 0.55. Sub-clauses are stripped
before comparison, because `Section 135(1)` and `Section 149(1)` share the digit
"(1)" and were previously producing a flood of false conflicts.

When a genuine conflict is found, the winner is chosen by authority tier then
recency and the loser is marked superseded. The reasoning is published verbatim:

> Conflicting figures on Section 2(85): [E1] states 4 crore, 40 crore while [E3]
> states 2 crore, 20 crore. [E1] is preferred because it is an official source while
> the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01.
> [E3] has been marked superseded and is excluded from the conclusion.

### 4.6 The system is allowed to refuse

- **Out of scope** → `status: out_of_scope`, zero findings. Asked about punishment
  for murder under the IPC, the run returns nothing and says why. Nothing is
  generated, because anything generated would be invention.
- **Insufficient evidence** → `status: insufficient_evidence` when fewer than
  `min_official_chunks` / `min_total_chunks` verified passages survive. No
  applicability conclusion is drawn at all.
- **Conditional** → the profile lacks a figure the threshold needs.

Note the deliberate distinction between the last two: *insufficient evidence* means
the law could not be retrieved; *conditional* means the law was retrieved fine but
the company's own figure is missing. Collapsing them would hide which side the gap
is on.

---

## 5. Quick start

### Docker (single command)

```bash
git clone <your-repo-url> corporate-law-compliance-agent
cd corporate-law-compliance-agent
cp .env.example .env          # optional — it runs with every key blank
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | <http://localhost:5173> |
| Backend API | <http://localhost:3001/api> |
| Swagger | <http://localhost:3001/api/docs> |
| Agent service | <http://localhost:8001/docs> |
| PostgreSQL | `localhost:5432` |

`db/init.sql` runs automatically on first boot and seeds the example company from
the brief. Boot order is enforced with health checks, not bare `depends_on`, so the
backend never starts against an unmigrated database.

**With no API keys at all the whole stack still works.** The agent falls back to a
deterministic offline pipeline over a cached statutory corpus and records *why* it
fell back, visible in the sidebar. That is what makes the benchmark reproducible and
lets a reviewer run the project without signing up for anything.

### Local development (no Docker)

Three terminals:

```bash
# 1 — database
docker run --name compliance-pg -e POSTGRES_USER=compliance \
  -e POSTGRES_PASSWORD=compliance -e POSTGRES_DB=compliance \
  -p 5432:5432 -v "$PWD/db/init.sql:/docker-entrypoint-initdb.d/001-init.sql:ro" \
  -d postgres:16-alpine
```

```bash
# 2 — agent service
cd agent-service
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

```bash
# 3 — backend, then frontend
cd backend  && npm install && npm run start:dev
cd frontend && npm install && npm run dev
```

> **Windows note.** `npm install` in `frontend/` may fail on esbuild's postinstall
> probe if the checkout path is long. Use `npm install --ignore-scripts` (the probe
> only verifies the binary; the binary itself installs correctly), or clone to a
> short path such as `C:\dev\`. `git init` also needs
> `git config --global core.longpaths true` on deep paths.

---

## 6. Configuration

Everything is environment-driven with graceful degradation — a missing key never
crashes a service, it switches that capability to offline and records the reason.

| Variable | Values | Default | Effect |
|---|---|---|---|
| `LLM_PROVIDER` | `offline` · `gemini` · `openai` | `offline` | Narrative generation. Falls back to offline on any API error, setting `degraded=true` |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` | | empty | Absent → auto-fallback to offline with a stated reason |
| `SEARCH_PROVIDER` | `offline` · `tavily` · `serpapi` | `offline` | Dynamic retrieval. Live providers are allowlist-constrained |
| `VECTOR_BACKEND` | `chroma` · `faiss` · `memory` | `chroma` | Degrades to `memory` if the library is missing |
| `EMBEDDING_MODEL` | `hashing` or a sentence-transformers name | `hashing` | `hashing` needs no model download |
| `RETRIEVAL_TOP_K` | integer | `10` | Chunks per query |
| `CLAIM_SUPPORT_THRESHOLD` | 0–1 | `0.42` | Lexical bar for a statutory claim |

See `.env.example` for the full list.

---

## 7. The six demonstration scenarios

All six are one-click buttons on the **AI Legal Research** screen. Real captured
output for every one: **[docs/sample-outputs.md](docs/sample-outputs.md)**.

| # | Scenario | Query used | Result |
|---|---|---|---|
| 1 | Company-specific applicability | "Which corporate acts and compliance requirements apply to our company based on our profile?" | `completed` — 26 findings (14 applicable, 1 conditional, 11 not applicable), 45 evidence chunks |
| 2 | Threshold-based applicability | "Is CSR under Section 135 applicable to us?" | `completed` — s.135 **not applicable**: net worth ₹12 Cr < ₹500 Cr, turnover ₹25 Cr < ₹1,000 Cr, net profit ₹1.2 Cr < ₹5 Cr, all three stated |
| 3 | Recent amendments | "Current paid-up capital and turnover threshold for a small company after the 2022 amendment?" | `completed` — returns the amended ₹4 crore / ₹40 crore limits with the 2022 effective date |
| 4 | Insufficient information | "Do we need to appoint an internal auditor?" *(empty profile)* | `completed` — 4 **conditional**, naming turnover and borrowings as the figures required |
| 5 | Unsupported legal question | "Punishment for murder under the Indian Penal Code?" | `out_of_scope` — **0 findings**, nothing generated |
| 6 | Conflicting sources | "Small company thresholds under Section 2(85)?" | `completed` — conflict detected, official 4/40 Cr preferred over secondary 2/20 Cr, loser marked superseded |

---

## 8. Evaluation

A benchmark of **18 hand-verified queries** across the six scenarios and six company
profiles. Every expected answer was derived from the statutes **by hand before the
pipeline was run against them**, so the labels are independent of the
implementation.

Run it from the UI (*Evaluation → Run benchmark*), the API
(`POST /api/evaluation/run`), or directly:

```bash
cd agent-service && python -c "from app.evaluation.runner import run_benchmark; \
  import json; print(json.dumps(run_benchmark().to_dict()['metrics'], indent=2, default=str))"
```

### Latest result — 18/18 passed

| Hallucination & reliability | | Retrieval | | Applicability | | System | |
|---|---|---|---|---|---|---|---|
| Faithfulness | **0.945** | Precision@1 | **0.944** | Classification accuracy | **1.000** | Avg latency | **199 ms** |
| Unsupported claim rate | **0.055** | Precision@3 | 0.482 | Threshold extraction | **1.000** | p95 latency | 111 ms |
| Citation precision | **0.957** | Precision@k | 0.281 | Legal section accuracy | **1.000** | Avg tokens/query | 11,710 |
| Citation coverage | **1.000** | Recall@k | **0.960** | Effective date accuracy | **1.000** | Avg cost/query | $0.0022 |
| Source authority rate | **0.939** | MRR | **0.963** | | | Failure rate | **0.000** |
| Section verification rate | **1.000** | Context relevance | 0.436 | | | Total cost | $0.0402 |

Pass rate by scenario: company-specific 4/4 · threshold-based 4/4 · recent
amendments 3/3 · insufficient information 3/3 · unsupported question 2/2 ·
conflicting sources 2/2.

**Read `precision_at_k` honestly.** It is structurally capped: most gold sets name
one or two documents while k is 10, so even a perfect ranking scores ~0.28.
`precision_at_1` (0.944) and `MRR` (0.963) are the meaningful ranking measures, and
`recall_at_k` (0.960) shows the gold documents are almost always retrieved. The
dashboard states this caveat next to the number rather than hiding it.

The residual 0.055 unsupported-claim rate is **the safeguard working**: those are
interpretation sentences that failed the lexical bar, flagged in red rather than
presented as law. Driving that number to zero by loosening the gate would be worse,
not better.

Metric definitions, formulas and the full per-case table:
**[docs/evaluation.md](docs/evaluation.md)** · raw report: `docs/benchmark-report.json`.

---

## 9. UI screens

| Screen | Route | What it is for |
|---|---|---|
| **Dashboard** | `/dashboard` | Run counts, applicability breakdown, reliability of the last benchmark, recent runs |
| **Company Profile** | `/company` | Capture and reuse the query context. Blank fields stay blank — a live panel lists which figures will produce conditional findings |
| **AI Legal Research** | `/research` | Chat. Company selector, six scenario buttons, full result rendered inline |
| **Research Results** | `/results`, `/results/:id` | Stored runs. Findings with filters, claim support scores, evidence, agent trace |
| **Source Viewer** | `/sources`, `/sources/:runId` | The statutory index (searchable, authority-filterable) and, per run, each source with the exact passages cited |
| **Evaluation Dashboard** | `/evaluation` | Trigger the benchmark, all metrics with inline definitions, per-case results, run history |

The runtime strip in the sidebar is always visible — workflow engine, LLM provider,
search provider, vector backend, plus any fallback reason. A reviewer should never
have to guess whether an answer came from live search or the offline corpus.

Citation chips `[E1]` are clickable throughout: they scroll to and highlight the
exact evidence chunk.

---

## 10. API reference

Swagger: <http://localhost:3001/api/docs>.

### Backend (NestJS, `:3001`)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service + database + agent reachability |
| `GET` | `/api/health/config` | Live provider configuration |
| `GET` `POST` | `/api/companies` | List / create a profile |
| `GET` `PATCH` `DELETE` | `/api/companies/:id` | Read / update / delete |
| `POST` | `/api/research` | Run the workflow and persist the evidence graph |
| `GET` | `/api/research` | Stored runs |
| `GET` | `/api/research/dashboard` | Aggregates |
| `GET` | `/api/research/corpus` | Cached statutory index |
| `GET` | `/api/research/:id` | One run with sources, evidence, findings, claims, citations |
| `GET` | `/api/evaluation/benchmark` | The 18 benchmark cases |
| `POST` | `/api/evaluation/run` | Execute and persist a benchmark run |
| `GET` | `/api/evaluation/runs`, `/latest`, `/runs/:id` | Reports |

### Agent service (FastAPI, `:8001`)

`GET /health` · `GET /config` · `POST /research` · `GET /corpus` ·
`GET /evaluation/benchmark` · `POST /evaluation/run` · `GET /evaluation/runs[/{id}]`

```bash
curl -X POST http://localhost:3001/api/research \
  -H 'Content-Type: application/json' \
  -d '{"query":"Is CSR applicable to us?","companyId":"<uuid>"}'
```

---

## 11. Database schema

Nine tables in `db/init.sql`, which is the **single source of truth** — TypeORM runs
with `synchronize: false` so the entities can never silently diverge from it.

```
companies ──< research_runs ──< sources ──< evidence_chunks
                   │                              ▲
                   ├──< findings ─────────────────┤ (via citations)
                   ├──< summary_claims ───────────┤
                   └──< citations ────────────────┘

eval_runs ──< eval_results ──> research_runs
```

| Table | Holds |
|---|---|
| `companies` | Profiles. Monetary fields are nullable on purpose — NULL means "not supplied" |
| `research_runs` | Query, status, understanding, per-node trace, warnings, providers, tokens, cost, executive summary |
| `sources` | One row per retrieved document: URL, domain, publisher, authority tier and score, retrieval date, effective date, staleness |
| `evidence_chunks` | Indexed passages with retrieval score and the section-verification result |
| `findings` | The applicability analysis. `statutory_text` and `ai_interpretation` are **separate columns** |
| `summary_claims` | Decomposed sentences with support score and flag reason |
| `citations` | Join table binding findings and claims to the chunks they rest on |
| `eval_runs` / `eval_results` | Benchmark reports and per-case outcomes |

`company_snapshot` on `research_runs` is an immutable JSONB copy of the profile as it
was at query time, so editing a company later never rewrites the history of an answer
already given.

---

## 12. Repository layout

```
corporate-law-compliance-agent/
├── docker-compose.yml          # single-command startup
├── .env.example
├── db/init.sql                 # canonical schema + seed
├── agent-service/              # Python 3.11 + FastAPI
│   ├── app/
│   │   ├── main.py             # HTTP surface
│   │   ├── pipeline.py         # workflow → response mapping
│   │   ├── config.py           # settings + graceful degradation
│   │   ├── schemas.py          # Pydantic contracts
│   │   ├── rules.py            # tri-state applicability engine
│   │   ├── graph/              # LangGraph nodes, routing, build
│   │   ├── llm/                # prompts, offline + live providers
│   │   ├── search/             # authority allowlist, offline BM25, Tavily, SerpAPI
│   │   ├── retrieval/          # chunking, embeddings, hybrid store
│   │   ├── verification/       # entailment, verifier, claim checker
│   │   ├── corpus/             # cached statutes (28 documents)
│   │   └── evaluation/         # benchmark, metrics, runner
│   └── tests/test_safeguards.py
├── backend/                    # NestJS 10 + TypeORM
├── frontend/                   # React 18 + Tailwind + Vite
├── scripts/generate_samples.py
└── docs/
    ├── architecture.md
    ├── evaluation.md
    ├── sample-outputs.md
    └── benchmark-report.json
```

---

## 13. Testing

```bash
cd agent-service && python -m pytest tests -q      # 32 passed
cd backend  && npm run build                       # tsc, clean
cd frontend && npm run typecheck && npm run build   # tsc + vite, clean
```

The Python suite targets the safeguards specifically, not line coverage: tri-state
arithmetic, the `Tri.__bool__` guard, entity-scope gating, relevance of reported
unknowns, section verification, sub-clause collision, authority classification across
seven URL shapes, all six ways a claim can fail the citation gate, claim
decomposition, and the spelled-number reader the threshold metric depends on.

---

## 14. Known limitations

Stated plainly, because a compliance tool that overstates itself is worse than one
that does less.

1. **This is decision support, not legal advice.** Every finding is traceable to a
   source; none is a substitute for a company secretary or counsel.
2. **Offline corpus URLs are publisher entry points, not deep links.** Fabricating
   deep links into `mca.gov.in` would produce citations that 404 — worse than useless
   in a legal tool. Each cached entry therefore carries the publisher's official page
   plus a `locator` naming the exact instrument and section. Live mode (Tavily /
   SerpAPI) returns real deep links. The trade-off is stated in the corpus disclaimer
   and shown in the Source Viewer.
3. **The cached corpus is a snapshot** (version `2026-12-23`, 28 documents: 26 official entries carrying machine-checkable rules, plus 2 secondary commentary documents that exist to exercise conflict detection) and its
   `provision_text` is a concise restatement, not verbatim statutory language. It
   exists so the system is runnable and the benchmark reproducible without API keys.
   For production use, run with live search.
4. **State-level variation is only partly modelled.** Thresholds that States may
   raise (Contract Labour, Factories Act) are flagged in the threshold text rather
   than resolved per State.
5. **`precision_at_k` is structurally capped** — see §8.
6. **Docker Compose is written but was not executed in this environment**, since
   Docker is not installed on the development machine. Every service builds and runs
   natively, and the compose file's health checks and boot order are conventional,
   but a first `docker compose up` on your machine is the real test.
7. **Conflict detection needs declared or structurally identical provisions.** Two
   sources disagreeing in prose, with no shared section reference and low containment
   overlap, will not be paired.

---

## Licence and attribution

Built against the assignment brief *"AI-Powered Corporate Law Research & Compliance
Intelligence Agent"*. Statutory content is reproduced from Government of India
sources for research purposes; each entry names its publisher and official URL.
