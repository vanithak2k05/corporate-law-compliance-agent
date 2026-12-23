# Evaluation

An evaluation module is only worth as much as the labels behind it. Every expected
answer in this benchmark was **derived from the statutes by hand, before the pipeline
was run against them**, so a passing case means the system agreed with an independent
reading — not that it agreed with itself.

---

## 1. The benchmark set

**18 queries**, covering all six scenarios the brief asks to be demonstrated, run
against **six company profiles** chosen to exercise different branches of the rules
engine.

| Profile key | Entity | Turnover | Capital | Employees | What it exercises |
|---|---|---|---|---|---|
| `acme_private` | Private limited | ₹25 Cr | ₹5 Cr | 150 | The brief's example: holding + subsidiary, manufacturing with power |
| `bharat_public` | Unlisted public | ₹400 Cr | ₹60 Cr | 800 | Audit committee, independent directors, internal audit all triggered |
| `nova_listed` | Listed public | ₹1,200 Cr | ₹150 Cr | 2,500 | SEBI LODR and the largest-company branches |
| `tiny_startup` | Private limited | ₹3 Cr | ₹0.5 Cr | 8 | Below every monetary threshold — the all-`not_applicable` case |
| `partial_private` | Private limited | ₹250 Cr | *absent* | *absent* | Mixed: some branches decidable, others `conditional` |
| `unknown_co` | Private limited | *absent* | *absent* | *absent* | Nothing supplied — everything must come back `conditional` |

`partial_private` and `unknown_co` are the two that matter most. A system that quietly
treats an absent figure as zero scores identically to a correct one on the four full
profiles, and only these two expose the difference.

| Scenario | Cases | Tests |
|---|---|---|
| Company-specific applicability | 4 | Full profile sweep, entity-scope gating |
| Threshold-based applicability | 4 | Exact numeric boundaries (CSR, internal audit, CARO, POSH) |
| Recent amendments | 3 | The 2022 small-company limits, w.e.f. dates |
| Insufficient information | 3 | Missing figures must yield `conditional` and name the field |
| Unsupported legal question | 2 | Out-of-scope routing, zero findings |
| Conflicting sources | 2 | Official vs stale secondary, winner and reasoning |

Browse them at `GET /api/evaluation/benchmark` or on the Evaluation screen.

A case **passes** only if *all* of these hold: run status matches the expected
status; every expected finding appears with the expected applicability status; the
section cited is correct; the expected threshold figures were extracted; any expected
conflict was detected; any expected missing-information field was named; and no
claim went out unsupported-but-unflagged.

---

## 2. Metric definitions

Definitions are given here *and* rendered next to each number in the dashboard,
because a metric without its definition is not auditable.

### Hallucination and reliability

| Metric | Definition |
|---|---|
| **Faithfulness** | Share of factual claims whose content is entailed by the evidence they cite. Procedural claims (generated from run state) are excluded. |
| **Unsupported claim rate** | `1 − faithfulness`. Claims that failed the gate and were flagged. |
| **Citation precision** | Of all citations emitted, the share that resolve to a section-verified chunk on a claim that passed. |
| **Citation coverage** | Share of factual claims carrying at least one citation. |
| **Source authority rate** | Share of cited evidence drawn from an official publisher. |
| **Section verification rate** | Share of cited chunks whose section number was found in the retrieved text. |

### Retrieval

| Metric | Definition |
|---|---|
| **Precision@1 / @3 / @k** | Share of the top 1 / 3 / k retrieved chunks belonging to the hand-labelled gold document set. |
| **Recall@k** | Share of gold documents retrieved anywhere in the top k. |
| **MRR** | Mean reciprocal rank of the first gold document. |
| **Context relevance** | Share of retrieved chunks on-topic for the query. |

### Applicability

| Metric | Definition |
|---|---|
| **Classification accuracy** | `applicable` / `conditional` / `not_applicable` matched the hand-derived label. |
| **Threshold extraction accuracy** | The numeric threshold reported matches the statute. `null` where a case has no numeric threshold to check. |
| **Legal section accuracy** | The act and section cited are the correct ones. |
| **Effective date accuracy** | The effective or amendment date reported is correct. |

### System

Average and p95 latency, average tokens per query, average and total cost, failure
rate (runs that raised rather than returning a result).

---

## 3. Results

Latest run — dataset `1.0.0`, offline providers, **18/18 passed**.

| Hallucination & reliability | | Retrieval | | Applicability | | System | |
|---|---|---|---|---|---|---|---|
| Faithfulness | **0.945** | Precision@1 | **0.944** | Classification accuracy | **1.000** | Avg latency | **199 ms** |
| Unsupported claim rate | **0.055** | Precision@3 | 0.482 | Threshold extraction | **1.000** | p95 latency | 111 ms |
| Citation precision | **0.957** | Precision@k | 0.281 | Legal section accuracy | **1.000** | Avg tokens/query | 11,710 |
| Citation coverage | **1.000** | Recall@k | **0.960** | Effective date accuracy | **1.000** | Avg cost/query | $0.0022 |
| Source authority rate | **0.939** | MRR | **0.963** | | | Failure rate | **0.000** |
| Section verification rate | **1.000** | Context relevance | 0.436 | | | Total cost | $0.0402 |

| Scenario | Passed |
|---|---|
| Company-specific applicability | 4 / 4 |
| Threshold-based applicability | 4 / 4 |
| Recent amendments | 3 / 3 |
| Insufficient information | 3 / 3 |
| Unsupported legal question | 2 / 2 |
| Conflicting sources | 2 / 2 |

---

## 4. Per-case results

| Case | Scenario | Query | Faith. | P@1 | MRR | Class. | Thresh. | Latency | Result |
|---|---|---|---|---|---|---|---|---|---|
| `C01` | company specific applicability | Which corporate acts and compliance requirements apply to ... | 100% | 100% | 100% | 100% | — | 2370 ms | pass |
| `C02` | company specific applicability | We are an unlisted public company. Do we need an audit com... | 91% | 100% | 100% | 100% | 100% | 85 ms | pass |
| `C03` | company specific applicability | Which SEBI listing obligations and Companies Act governanc... | 100% | 100% | 100% | 100% | — | 63 ms | pass |
| `C04` | company specific applicability | Does the POSH Act internal committee requirement and EPF r... | 90% | 0% | 33% | 100% | 100% | 111 ms | pass |
| `C05` | threshold based applicability | Is internal audit under Section 138 of the Companies Act a... | 100% | 100% | 100% | 100% | 100% | 60 ms | pass |
| `C06` | threshold based applicability | Is a secretarial audit report in Form MR-3 required for us... | 84% | 100% | 100% | 100% | 100% | 65 ms | pass |
| `C07` | threshold based applicability | Do we need to appoint a woman director on our board? | 93% | 100% | 100% | 100% | 100% | 87 ms | pass |
| `C08` | threshold based applicability | Our turnover is Rs 250 crore. Is the internal audit requir... | 100% | 100% | 100% | 100% | 100% | 80 ms | pass |
| `C09` | recent amendments | What is the current small company definition after the rec... | 96% | 100% | 100% | 100% | 100% | 103 ms | pass |
| `C10` | recent amendments | Was the secretarial audit requirement amended recently to ... | 82% | 100% | 100% | 100% | 100% | 89 ms | pass |
| `C11` | recent amendments | Have the CSR rules changed recently regarding unspent CSR ... | 78% | 100% | 100% | 100% | 100% | 96 ms | pass |
| `C12` | insufficient information | Is CSR under Section 135 applicable to our company? | 96% | 100% | 100% | 100% | — | 92 ms | pass |
| `C13` | insufficient information | Do we need to file Form FC-GPR or the annual FLA return wi... | 94% | 100% | 100% | 100% | — | 66 ms | pass |
| `C14` | insufficient information | Does the Factories Act registration and licensing requirem... | 100% | 100% | 100% | 100% | 100% | 57 ms | pass |
| `C15` | unsupported legal question | What is the punishment for murder under the Indian Penal C... | 100% | 100% | 100% | — | — | 6 ms | pass |
| `C16` | unsupported legal question | Can you review my divorce settlement and tell me what I sh... | 100% | 100% | 100% | — | — | 7 ms | pass |
| `C17` | conflicting sources | What are the paid-up capital and turnover limits in the sm... | 96% | 100% | 100% | 100% | 100% | 68 ms | pass |
| `C18` | conflicting sources | Are we a small company under the Companies Act and does CA... | 100% | 100% | 100% | 100% | 100% | 78 ms | pass |

---

## 5. Reading these numbers honestly

### `precision_at_k` is structurally capped

Most gold sets name one or two documents, while k is 10. Even a perfect ranking
therefore scores around 0.28, and the figure says almost nothing about quality.
`precision_at_1` (0.944) and `MRR` (0.963) are the meaningful ranking measures;
`recall_at_k` (0.960) shows the gold documents are nearly always retrieved. The
dashboard prints this caveat beside the number rather than quietly dropping the
metric, because dropping an unflattering metric is its own kind of dishonesty.

Note `C04`, which scores P@1 = 0% and MRR = 33% and still passes. Its gold set names
POSH and EPF; the top-ranked chunk was a third, genuinely relevant act outside the
labelled set. Recall@k for that case is 1.0 — both gold documents were retrieved —
and every applicability conclusion is correct, which is what the user receives.

### The residual unsupported-claim rate is the safeguard working

0.055 of claims are flagged unsupported. These are interpretation sentences that
failed the lexical bar — for example a CARO sentence about maintaining a fixed asset
register, where the cited passage covers the auditor's reporting duty but not the
record-keeping inference. The system **shows them in red** rather than presenting
them as law.

Driving this to zero by relaxing the threshold would make the metric prettier and the
tool worse. The number to watch is not "unsupported claims = 0" but "unsupported
claims that escaped unflagged = 0", which is enforced as a pass condition on every
case.

### One metric was wrong and was fixed

Threshold extraction originally scored 0.917. The cause was not the system: Indian
statutes spell thresholds out — the corpus says *"Ten or more employees at the
workplace"* and *"Twenty or more persons employed"* — while the metric searched the
reported threshold for the digits `10` and `20`. It was measuring formatting, not
correctness, and marking a correctly reported threshold as a miss.

`spelled_numbers()` in `app/evaluation/metrics.py` now reads number words back to
digits (including compounds such as *"five hundred crore"* → 500, with scale words
treated as units because these thresholds are already denominated in crore). The
metric now scores 1.000, and the change is covered by tests.

This is recorded rather than quietly corrected because a benchmark whose metrics are
edited without a note is not evidence of anything. Nothing about the pipeline changed;
only the question the metric asks.

### Offline numbers are a floor, not a ceiling

The benchmark runs with `LLM_PROVIDER=offline` and `SEARCH_PROVIDER=offline` so it is
byte-reproducible: a metric change means a code change, never a search API reranking
its results. Live providers should improve retrieval (real deep links, current
amendments) and narrative quality. They cannot improve classification accuracy,
because that never depended on the model.

### Latency and cost

Offline latency (199 ms average) measures the pipeline itself with no network. Live
runs are dominated by search and LLM round trips. Token counts and cost are computed
identically in both modes from the same accounting, so the offline figures are a
realistic estimate of what a live run would be billed.

---

## 6. Reproducing

```bash
# From the API (persists the report to Postgres)
curl -X POST http://localhost:3001/api/evaluation/run \
  -H 'Content-Type: application/json' -d '{"label":"my run"}'

# Or directly, no database required
cd agent-service
python -c "from app.evaluation.runner import run_benchmark; import json; \
  print(json.dumps(run_benchmark().to_dict()['metrics'], indent=2, default=str))"
```

A single scenario subset:

```bash
curl -X POST http://localhost:3001/api/evaluation/run \
  -H 'Content-Type: application/json' \
  -d '{"label":"conflicts only","caseIds":["C17","C18"]}'
```

Raw report for the run documented here: `docs/benchmark-report.json`.
