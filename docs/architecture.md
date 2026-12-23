# Architecture

This document explains *why* the system is shaped the way it is. For setup and the
headline numbers, see the [README](../README.md).

---

## 1. The central design decision

A legal research tool that lets a language model decide whether ₹25 crore clears a
₹200 crore threshold is not a legal research tool. It is a plausible-sentence
generator pointed at statutes.

So the system is split along one line: **what can be computed is computed, and only
what must be written is written.**

| Decision | Made by | Why |
|---|---|---|
| Is this question about Indian corporate law? | LLM (classification only) | Judgement, no legal content produced |
| Which sources to search for | LLM (plan only) | Judgement, no legal content produced |
| Which passages are relevant | Hybrid retrieval, scored | Deterministic and measurable |
| Is this source authoritative? | Domain allowlist | A fact about the URL, not an opinion |
| Does the cited section appear in this text? | String verification | A fact about the text |
| **Does this company cross this threshold?** | **Python arithmetic** | **The answer is a number comparison. Nothing is gained by asking a model, and correctness is lost.** |
| How to phrase the answer for a business reader | LLM | Genuinely a writing task |
| Is each written sentence supported by evidence? | Claim gate | Mechanical check on the writing task |

The language model is used where language is the product. It is kept away from every
place where the product is a fact.

---

## 2. Service boundaries

### Agent service (Python, FastAPI, `:8001`)

Pure research. **No database connection, no user state.** Takes a query plus an
optional company profile and returns a complete evidence graph.

This isolation is deliberate and it pays off three ways:

- The benchmark executes 18 end-to-end queries in ~3 seconds without Postgres.
- `scripts/generate_samples.py` runs the whole pipeline with nothing but Python.
- A reviewer can read `app/` and understand the research logic without wading
  through persistence code.

### Backend (NestJS, `:3001`)

Owns persistence, validation and the audit trail.

- **Validation that preserves "unknown".** `class-validator` with
  `whitelist: true, forbidNonWhitelisted: true`. Critically, no absent monetary
  field is defaulted to zero — absent must reach the rules engine as `null`.
- **Atomic persistence.** The whole graph (sources → chunks → findings/claims →
  citations) is written in one transaction, so a half-saved run can never be read
  back and mistaken for a complete answer with missing citations.
- **Citation rebuilding.** On read, `[E#]` refs are reconstructed from the citation
  rows, so an answer stays auditable long after it was generated.

### Frontend (React + Tailwind, nginx)

Six screens. nginx serves the SPA and proxies `/api/` to the backend on the same
origin, so there is no CORS round trip and the client uses identical relative URLs
in development (via the Vite proxy) and production.

---

## 3. Request lifecycle

```
POST /api/research { query, companyId }
  │
  ├─ 1. Load the company, map camelCase → snake_case, `?? null` preserved
  │
  ├─ 2. POST agent:8001/research
  │     │
  │     ├─ query_understanding   intent, entities, scope, search plan
  │     │     └─ out of scope? → finalize_out_of_scope → return, 0 findings
  │     │
  │     ├─ legal_research        search → chunk → embed → index → retrieve top-k
  │     │
  │     ├─ source_verification   authority tier · section verification ·
  │     │                        staleness · conflict detection
  │     │     └─ too little verified official evidence?
  │     │           → finalize_insufficient → return, no conclusion
  │     │
  │     ├─ applicability_analysis  tri-state rules per provision
  │     │
  │     └─ summary_generation     narrative → decompose → claim gate
  │
  ├─ 3. Persist the whole graph in ONE transaction
  │
  └─ 4. Return the run with citation refs rebuilt
```

---

## 4. The applicability rules engine

### Declarative conditions

Every corpus entry carries an `applicability` block: an `entity_scope` list plus a
condition tree of `any` / `all` / `not` nodes over leaf comparisons
(`{field, op, value, label}`). The `label` is what the user eventually reads, so the
explanation and the computation can never drift apart — they are the same object.

### Tri-state logic

```python
class Tri(str, Enum):
    TRUE = "true"; FALSE = "false"; UNKNOWN = "unknown"

    def __bool__(self):          # deliberately unusable
        raise TypeError(...)
```

| Node | TRUE when | FALSE when | otherwise |
|---|---|---|---|
| `any` | any child TRUE | all children FALSE | UNKNOWN |
| `all` | all children TRUE | any child FALSE | UNKNOWN |
| `not` | child FALSE | child TRUE | UNKNOWN |
| leaf | comparison holds | comparison fails | value is `None` |

The `__bool__` guard exists because the single most dangerous bug in this system
would be a missing figure silently reading as "threshold not met". Making the type
unusable in a boolean context means that bug cannot be written by accident.

### Relevance of reported unknowns

Evaluating `any[A, all[B, C]]` where B is FALSE: the second branch is FALSE whatever
C is. If C's field was not supplied, it would be wrong to tell the user that field is
missing — supplying it could not change the answer.

So each subtree returns its own accumulator and `_combine` keeps only the branches
that actually decided the outcome:

- `any` → TRUE: keep the satisfied branches. UNKNOWN: keep the unknown branches.
  FALSE: keep the failed branches.
- `all` → FALSE: keep only the failed branches. UNKNOWN: keep unknown plus satisfied.

Concretely, for s.138 internal audit against a bare private company, the engine
reports exactly `turnover` and `borrowings` as needed — not `deposits`, which lives
in a public-company branch already excluded by entity type.

### Entity scope as a hard gate

Scope is checked *before* any condition. A provision binding only public companies is
`not_applicable` for a private company **because it is out of scope**, with
`scope_excluded = True` and a plain-language reason — and no financial figure is
consulted at all. Reporting it as "thresholds not met" would imply that growing into
the threshold would make it apply, which is false.

---

## 5. Retrieval

### Chunking

Section-aware. The heading (`Act - Section`) is repeated into the chunk body, because
lexical scoring on a bare paragraph loses the one signal that tells a verifier which
provision the text belongs to. Headings are assembled from the parts that exist, so a
source with no section number never renders as `"Apprentices Act, 1961 - None"`.

### Embeddings

Default is a dependency-free **hashing embedder**: blake2b signed hashing over
tokens, bigrams and character 4-grams into 512 dimensions. It needs no model
download, which is what makes a zero-key cold start possible. Set `EMBEDDING_MODEL`
to a sentence-transformers name (plus `requirements-optional.txt`) for true dense
embeddings.

### Hybrid scoring

`0.6 × dense + 0.4 × BM25`. Statutory text is full of shared boilerplate, so pure
dense retrieval confuses provisions that read alike; pure lexical retrieval misses
paraphrased queries. The lexical half also keeps exact section numbers and form names
(`AOC-4`, `MGT-7A`) retrievable, which dense vectors handle poorly.

The store is **ephemeral per run** — each research call builds its own collection
from what it just retrieved. Nothing leaks between runs, and a stale index can never
contaminate a later answer.

### Adaptive query planning

Early versions always issued the top six topic probes plus nine domain sweeps, which
roughly doubled latency and tokens on narrow questions. Now:

- Topic selection uses an adaptive band (`_TOPIC_SCORE_BAND = 0.55` of the best
  score) rather than a fixed count.
- Domain sweeps fire only for genuinely enumerative phrasing (`BROAD_PATTERN`), and
  never when a specific section was named.

Effect on the benchmark: MRR 0.599 → 0.963, latency 210 ms → 171 ms, tokens 21,749 →
11,713, with the pass rate unchanged at 18/18.

---

## 6. Verification

### Section verification

Does the retrieved text actually contain the section being cited? Chunks that fail
are excluded from the conclusion. Sources cited by name rather than section (RBI
master directions, apprenticeship rules) carry `section: null` and are not penalised
for lacking digits — an early bug had these failing verification and silently losing
the whole finding.

### Conflict detection

Gated by **provision identity** before any numeric comparison. Two chunks address the
same rule if:

1. the corpus declares `conflicts_with`, or
2. same act **and** same base section number (parenthesised sub-clauses stripped), or
3. one is official with a section and the other is unsectioned commentary whose
   containment overlap is ≥ 0.55.

Rule 2's sub-clause stripping fixed a real failure: `Section 135(1)` and
`Section 149(1)` share the digit "(1)", and treating that as part of the identity
produced 28 spurious conflict warnings on a single run.

Resolution is by authority tier, then recency. The loser is marked superseded and
excluded, and the reasoning is published verbatim on the finding.

---

## 7. Graceful degradation

Every external dependency has a working fallback, and every fallback records *why*
it happened.

| Dependency | Missing → | Recorded |
|---|---|---|
| LangGraph | `SequentialWorkflow` with identical routing | `GET /config` → `workflow_engine` |
| Gemini / OpenAI key | Deterministic offline provider | `llm_fallback_reason` |
| Tavily / SerpAPI key | Offline BM25 over the cached corpus | `search_fallback_reason` |
| ChromaDB / FAISS | In-memory hybrid store | Logged at startup |
| sentence-transformers | Hashing embedder | `embedding_model` |
| Live LLM call fails mid-run | Offline handler for that node | `degraded: true` on the run |

The sidebar surfaces all of it permanently. This is not polish — a reviewer reading
a citation needs to know whether it came from a live deep link or a cached snapshot,
and being able to see that without asking is the difference between an auditable
answer and a trustworthy-looking one.

---

## 8. Why offline mode exists at all

Three reasons, in order of importance:

1. **Reproducibility.** A benchmark whose numbers move because a search API reranked
   its results is not a benchmark. Offline mode is byte-reproducible, so a metric
   change means a *code* change.
2. **Reviewability.** Anyone can clone and run this with no accounts and no spend.
3. **A control.** Running the same 18 cases offline and live isolates how much of the
   quality comes from retrieval versus from the safeguards.

Its cost is stated honestly in the corpus disclaimer and in the README's limitations:
the cached `provision_text` is a concise restatement rather than verbatim statute, and
URLs are publisher entry points plus a `locator`, not deep links. Fabricating deep
links would have produced citations that 404 — far worse in a legal tool than an
honest landing page plus an exact locator.
