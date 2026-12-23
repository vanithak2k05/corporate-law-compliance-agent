"""
Regenerate docs/sample-outputs.md from real pipeline runs.

    cd agent-service && python ../scripts/generate_samples.py

Runs the six scenarios the assignment asks to be demonstrated and writes
both the raw JSON and a readable markdown rendering. Nothing here is
hand-written prose about the output: the document is produced from what
the pipeline actually returned, so it cannot drift from the code.
"""
from __future__ import annotations

import json
import logging
import pathlib
import sys

# Allow running from either the repo root or agent-service/.
ROOT = pathlib.Path(__file__).resolve().parent.parent
if (ROOT / "agent-service").is_dir():
    sys.path.insert(0, str(ROOT / "agent-service"))

logging.disable(logging.WARNING)

from app.pipeline import run_research          # noqa: E402
from app.schemas import CompanyProfile, ResearchRequest  # noqa: E402

ACME = CompanyProfile(
    name="Acme Manufacturing Private Limited",
    company_type="private_limited",
    industry="Manufacturing",
    turnover_inr_cr=25.0,
    paid_up_capital_inr_cr=5.0,
    net_worth_inr_cr=12.0,
    net_profit_inr_cr=1.2,
    borrowings_inr_cr=30.0,
    employee_count=150,
    women_employee_count=42,
    contract_worker_count=25,
    has_subsidiary=True,
    is_subsidiary=True,
    uses_power_in_mfg=True,
    state="Tamil Nadu",
)

# Deliberately empty: scenario 4 exists to show what happens when the
# figures a threshold depends on were never supplied.
NASCENT = CompanyProfile(name="Nascent Private Limited", company_type="private_limited")

SCENARIOS = [
    ("1. Company-specific applicability",
     "Which corporate acts and compliance requirements apply to our company "
     "based on our profile?", ACME),
    ("2. Threshold-based applicability",
     "Is CSR under Section 135 of the Companies Act 2013 applicable to us?", ACME),
    ("3. Recent amendments",
     "What is the current paid-up capital and turnover threshold for a small "
     "company after the 2022 amendment?", ACME),
    ("4. Insufficient information",
     "Do we need to appoint an internal auditor?", NASCENT),
    ("5. Unsupported legal question",
     "What is the punishment for murder under the Indian Penal Code?", ACME),
    ("6. Conflicting sources",
     "What are the small company thresholds under Section 2(85) of the "
     "Companies Act 2013?", ACME),
]

STATUS_WORD = {
    "applicable": "Applicable",
    "conditional": "Conditional",
    "not_applicable": "Not applicable",
    "not_established": "Not established",
}


def run_all() -> list[dict]:
    out = []
    for title, query, profile in SCENARIOS:
        response = run_research(ResearchRequest(query=query, company=profile))
        payload = response.model_dump()
        out.append({
            "title": title,
            "query": query,
            "company": profile.name,
            "result": payload,
        })
        print(f"{title}: status={payload['status']} "
              f"findings={len(payload['findings'])} "
              f"evidence={len(payload['evidence'])} "
              f"warnings={len(payload['warnings'])}")
    return out


def render(runs: list[dict]) -> str:
    lines: list[str] = []
    add = lines.append

    add("# Sample test queries and generated output\n")
    add("Every block below is **real output** from the pipeline, captured in offline")
    add("mode (no API keys, deterministic and reproducible). Regenerate with:\n")
    add("```bash")
    add("cd agent-service && python ../scripts/generate_samples.py")
    add("```\n")
    add("The two profiles used:\n")
    add("| Field | Acme Manufacturing Private Limited | Nascent Private Limited |")
    add("|---|---|---|")
    add("| Company type | private limited | private limited |")
    add("| Turnover | Rs 25 crore | *not supplied* |")
    add("| Paid-up capital | Rs 5 crore | *not supplied* |")
    add("| Net worth | Rs 12 crore | *not supplied* |")
    add("| Net profit | Rs 1.2 crore | *not supplied* |")
    add("| Borrowings | Rs 30 crore | *not supplied* |")
    add("| Employees | 150 (42 women, 25 contract) | *not supplied* |")
    add("| Structure | holding + subsidiary, uses power in manufacturing | *not supplied* |")
    add("| State | Tamil Nadu | *not supplied* |")
    add("")

    for scenario in runs:
        result = scenario["result"]
        usage = result.get("usage") or {}
        summary = result.get("summary") or {}

        counts: dict[str, int] = {}
        for finding in result["findings"]:
            counts[finding["status"]] = counts.get(finding["status"], 0) + 1

        add("---\n")
        add(f"## Scenario {scenario['title']}\n")
        add(f"**Query** — \"{scenario['query']}\"  ")
        add(f"**Profile** — {scenario['company']}  ")
        add(f"**Run status** — `{result['status']}`\n")
        add(f"Sources {len(result['sources'])} · evidence chunks {len(result['evidence'])} · "
            f"findings {len(result['findings'])} · latency {usage.get('latency_ms', '?')} ms · "
            f"tokens {usage.get('prompt_tokens', 0) + usage.get('completion_tokens', 0)}\n")

        if counts:
            add("Breakdown: " + ", ".join(
                f"**{value} {STATUS_WORD.get(key, key).lower()}**"
                for key, value in sorted(counts.items())) + "\n")

        if summary.get("executive_summary"):
            add("### Executive summary\n")
            add("> " + summary["executive_summary"].replace("\n", "\n> ") + "\n")

        if result["findings"]:
            add("### Applicability analysis (first five rows)\n")
            add("| Act | Section | Status | Company factor | Threshold | Effective |")
            add("|---|---|---|---|---|---|")
            for finding in result["findings"][:5]:
                threshold = (finding.get("threshold_text") or "—").replace("|", "/")
                threshold = threshold[:90] + ("…" if len(threshold) > 90 else "")
                add(f"| {finding['act_name']} "
                    f"| {finding.get('section_ref') or finding.get('rule_ref') or '—'} "
                    f"| {STATUS_WORD.get(finding['status'], finding['status'])} "
                    f"| {finding.get('company_factor') or '—'} "
                    f"| {threshold} | {finding.get('effective_date') or '—'} |")
            add("")

            detailed = next(
                (f for f in result["findings"] if f["status"] in ("applicable", "conditional")),
                None,
            )
            if detailed:
                label = (detailed.get("section_ref") or detailed.get("rule_ref") or "").strip()
                add(f"#### One finding in full — {detailed['act_name']} {label}\n")
                add(f"- **Status** — {STATUS_WORD.get(detailed['status'])}")
                add(f"- **Company factor** — {detailed.get('company_factor') or '—'}")
                add(f"- **Reason** — {detailed.get('reason') or '—'}")
                add(f"- **Threshold** — {detailed.get('threshold_text') or '—'}")
                add(f"- **Compliance requirement** — "
                    f"{detailed.get('compliance_requirement') or '—'}")
                add(f"- **Due date** — {detailed.get('due_date_text') or '—'}")
                add(f"- **Effective date** — {detailed.get('effective_date') or '—'}")
                add("- **Missing information** — "
                    f"{', '.join(detailed.get('missing_information') or []) or 'none'}")
                add(f"- **Decided by** — {detailed.get('decided_by')}")
                add(f"- **Citations** — "
                    f"{', '.join(detailed.get('citations') or []) or 'none'}")
                if detailed.get("statutory_text"):
                    text = detailed["statutory_text"].replace("\n", " ")[:500]
                    add(f"- **Statutory requirement (quoted from the cited source)** — {text}")
                if detailed.get("ai_interpretation"):
                    add("- **AI interpretation, not a statement of law** — "
                        f"{detailed['ai_interpretation']}")
                add("")

        conflicts = [f for f in result["findings"] if f.get("conflict_note")]
        if conflicts:
            add("### Conflict detected\n")
            for finding in conflicts:
                add(f"> {finding['conflict_note']}\n")

        if summary.get("missing_information"):
            add("### Information the agent did not have\n")
            for item in summary["missing_information"][:8]:
                add(f"- {item}")
            add("")

        if result["warnings"]:
            add("### Reliability warnings\n")
            for warning in result["warnings"]:
                add(f"- {warning}")
            add("")

        if result["evidence"]:
            add("### Evidence actually cited (first two chunks)\n")
            for chunk in result["evidence"][:2]:
                add(f"**[{chunk['ref']}]** {chunk.get('act_name') or ''} "
                    f"{chunk.get('section_ref') or ''} — `{chunk['authority_tier']}` · "
                    f"section verified: {chunk['section_verified']}  ")
                add(f"<{chunk.get('url', '')}>  ")
                add("")
                body = chunk["text"][:420].replace("\n", " ")
                add("> " + body + ("…" if len(chunk["text"]) > 420 else ""))
                add("")

        if result["trace"]:
            add("### Agent trace\n")
            add("| Node | Duration | Prompt tokens | Completion tokens |")
            add("|---|---|---|---|")
            for node in result["trace"]:
                add(f"| `{node['node']}` | {node['duration_ms']} ms "
                    f"| {node['prompt_tokens']} | {node['completion_tokens']} |")
            add("")

    return "\n".join(lines)


def main() -> None:
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    runs = run_all()
    (docs / "sample-runs.json").write_text(
        json.dumps(runs, indent=2, default=str), encoding="utf-8"
    )
    (docs / "sample-outputs.md").write_text(render(runs), encoding="utf-8")
    print(f"wrote {docs / 'sample-outputs.md'}")


if __name__ == "__main__":
    main()
