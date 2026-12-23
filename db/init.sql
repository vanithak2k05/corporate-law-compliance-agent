-- =====================================================================
--  AI-Powered Corporate Law Research & Compliance Intelligence Agent
--  PostgreSQL schema (canonical). Applied automatically by the
--  `postgres` service in docker-compose.yml on first start.
--
--  Design notes
--  ------------
--  * Every generated statement is traceable: summary_claims -> citations
--    -> evidence_chunks -> sources (URL + retrieved_at + authority tier).
--  * Statutory text and AI interpretation are stored in SEPARATE columns
--    so the UI can render them distinctly and never blur the two.
--  * Nothing is deleted on re-run; each research run is immutable history.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ---------------------------------------------------------------------
-- 1. Company profile management
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS companies (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                    TEXT        NOT NULL,
    cin                     TEXT,
    -- private_limited | public_limited | listed_public | opc | llp | section_8 | partnership
    company_type            TEXT        NOT NULL,
    is_listed               BOOLEAN     NOT NULL DEFAULT FALSE,
    industry                TEXT,
    -- All monetary amounts are stored in INR crore (numeric, 2dp) so the
    -- rules engine never has to guess units.
    turnover_inr_cr         NUMERIC(16, 2),
    paid_up_capital_inr_cr  NUMERIC(16, 2),
    net_worth_inr_cr        NUMERIC(16, 2),
    net_profit_inr_cr       NUMERIC(16, 2),
    borrowings_inr_cr       NUMERIC(16, 2),
    deposits_inr_cr         NUMERIC(16, 2),
    employee_count          INTEGER,
    women_employee_count    INTEGER,
    contract_worker_count   INTEGER,
    has_subsidiary          BOOLEAN,
    is_subsidiary           BOOLEAN,
    has_foreign_investment  BOOLEAN,
    uses_power_in_mfg       BOOLEAN,
    state                   TEXT,
    incorporation_date      DATE,
    financial_year_end      TEXT        DEFAULT '31-03',
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_companies_name ON companies (name);

-- ---------------------------------------------------------------------
-- 2. Research runs (one per user question)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS research_runs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id          UUID REFERENCES companies (id) ON DELETE SET NULL,
    -- Immutable snapshot of the profile as it was at query time.
    company_snapshot    JSONB,
    query               TEXT        NOT NULL,
    -- pending | running | completed | insufficient_evidence | out_of_scope | failed
    status              TEXT        NOT NULL DEFAULT 'pending',
    -- Output of the Query Understanding agent
    understanding       JSONB,
    -- Per-node timings / token counts, for the evaluation dashboard
    trace               JSONB,
    -- Generated narrative. The individual claims live in summary_claims;
    -- these three are the run-level prose the Summary agent produced.
    executive_summary   TEXT,
    uncertainty_notes   JSONB       NOT NULL DEFAULT '[]'::JSONB,
    missing_information JSONB       NOT NULL DEFAULT '[]'::JSONB,
    warnings            JSONB       NOT NULL DEFAULT '[]'::JSONB,
    error_message       TEXT,
    llm_provider        TEXT,
    search_provider     TEXT,
    latency_ms          INTEGER,
    prompt_tokens       INTEGER     NOT NULL DEFAULT 0,
    completion_tokens   INTEGER     NOT NULL DEFAULT 0,
    cost_usd            NUMERIC(12, 6) NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at        TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_runs_company ON research_runs (company_id);
CREATE INDEX IF NOT EXISTS idx_runs_created ON research_runs (created_at DESC);

-- ---------------------------------------------------------------------
-- 3. Sources (one row per distinct retrieved document)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sources (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id          UUID NOT NULL REFERENCES research_runs (id) ON DELETE CASCADE,
    url             TEXT        NOT NULL,
    domain          TEXT,
    title           TEXT,
    publisher       TEXT,
    -- official | secondary  (official = MCA, India Code, SEBI, RBI, labour.gov.in, egazette ...)
    authority_tier  TEXT        NOT NULL DEFAULT 'secondary',
    authority_score NUMERIC(4, 3) NOT NULL DEFAULT 0.0,
    retrieved_at    TIMESTAMPTZ NOT NULL,
    published_at    DATE,
    effective_date  DATE,
    is_stale        BOOLEAN     NOT NULL DEFAULT FALSE,
    raw_excerpt     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sources_run ON sources (run_id);

-- ---------------------------------------------------------------------
-- 4. Evidence chunks (retrieved + verified text spans)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS evidence_chunks (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id              UUID NOT NULL REFERENCES research_runs (id) ON DELETE CASCADE,
    source_id           UUID NOT NULL REFERENCES sources (id) ON DELETE CASCADE,
    -- Stable handle used inside generated text, e.g. [E3]
    ref                 TEXT        NOT NULL,
    text                TEXT        NOT NULL,
    act_name            TEXT,
    section_ref         TEXT,
    retrieval_score     NUMERIC(6, 4),
    rerank_score        NUMERIC(6, 4),
    -- Source Verification agent output
    section_verified    BOOLEAN     NOT NULL DEFAULT FALSE,
    verification_note   TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (run_id, ref)
);

CREATE INDEX IF NOT EXISTS idx_chunks_run ON evidence_chunks (run_id);

-- ---------------------------------------------------------------------
-- 5. Applicability findings (the heart of the output)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS findings (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id                  UUID NOT NULL REFERENCES research_runs (id) ON DELETE CASCADE,
    act_name                TEXT        NOT NULL,
    section_ref             TEXT,
    rule_ref                TEXT,
    -- applicable | conditional | not_applicable | not_established
    status                  TEXT        NOT NULL,
    -- Which company attribute drove the decision (e.g. "turnover_inr_cr = 25")
    company_factor          TEXT,
    -- Deterministic explanation produced by the rules engine
    reason                  TEXT,
    threshold_text          TEXT,
    threshold_json          JSONB,
    compliance_requirement  TEXT,
    due_date_text           TEXT,
    effective_date          DATE,
    -- Statutory text, quoted. Never paraphrased.
    statutory_text          TEXT,
    -- Clearly-labelled model interpretation. Rendered separately in the UI.
    ai_interpretation       TEXT,
    missing_information     JSONB       NOT NULL DEFAULT '[]'::JSONB,
    confidence              NUMERIC(4, 3),
    -- 'rules_engine' | 'llm' | 'rules_engine+llm'
    decided_by              TEXT        NOT NULL DEFAULT 'rules_engine',
    conflict_note           TEXT,
    display_order           INTEGER     NOT NULL DEFAULT 0,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_findings_run ON findings (run_id);
CREATE INDEX IF NOT EXISTS idx_findings_status ON findings (status);

-- ---------------------------------------------------------------------
-- 6. Summary claims + citations (claim-level traceability)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS summary_claims (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id          UUID NOT NULL REFERENCES research_runs (id) ON DELETE CASCADE,
    -- executive_summary | acts_and_sections | applicability | obligations
    -- | thresholds | missing_information | uncertainty
    section         TEXT        NOT NULL,
    text            TEXT        NOT NULL,
    -- statutory | interpretation | procedural
    claim_kind      TEXT        NOT NULL DEFAULT 'statutory',
    is_supported    BOOLEAN     NOT NULL DEFAULT FALSE,
    support_score   NUMERIC(4, 3),
    flagged_reason  TEXT,
    display_order   INTEGER     NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_claims_run ON summary_claims (run_id);

CREATE TABLE IF NOT EXISTS citations (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id      UUID NOT NULL REFERENCES research_runs (id) ON DELETE CASCADE,
    claim_id    UUID REFERENCES summary_claims (id) ON DELETE CASCADE,
    finding_id  UUID REFERENCES findings (id) ON DELETE CASCADE,
    chunk_id    UUID NOT NULL REFERENCES evidence_chunks (id) ON DELETE CASCADE,
    -- Did the cited chunk actually entail the claim?
    is_valid    BOOLEAN NOT NULL DEFAULT FALSE,
    score       NUMERIC(4, 3)
);

CREATE INDEX IF NOT EXISTS idx_citations_run ON citations (run_id);

-- ---------------------------------------------------------------------
-- 7. Evaluation module
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS eval_runs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    label               TEXT,
    dataset_version     TEXT,
    llm_provider        TEXT,
    search_provider     TEXT,
    total_queries       INTEGER     NOT NULL DEFAULT 0,
    -- status: running | completed | failed
    status              TEXT        NOT NULL DEFAULT 'running',
    -- Aggregate metric block, see agent-service/app/evaluation/metrics.py
    metrics             JSONB,
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at         TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS eval_results (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    eval_run_id         UUID NOT NULL REFERENCES eval_runs (id) ON DELETE CASCADE,
    case_id             TEXT        NOT NULL,
    scenario            TEXT,
    query               TEXT        NOT NULL,
    run_id              UUID REFERENCES research_runs (id) ON DELETE SET NULL,
    passed              BOOLEAN     NOT NULL DEFAULT FALSE,
    metrics             JSONB,
    diagnostics         JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_eval_results_run ON eval_results (eval_run_id);

-- ---------------------------------------------------------------------
-- 8. Seed data: the example scenario from the assignment brief
-- ---------------------------------------------------------------------
INSERT INTO companies (
    name, cin, company_type, is_listed, industry,
    turnover_inr_cr, paid_up_capital_inr_cr, employee_count,
    women_employee_count, contract_worker_count,
    has_subsidiary, is_subsidiary, uses_power_in_mfg, state
)
SELECT
    'Acme Manufacturing Private Limited', 'U29100TN2015PTC012345', 'private_limited', FALSE, 'Manufacturing',
    25.00, 5.00, 150,
    42, 25,
    TRUE, FALSE, TRUE, 'Tamil Nadu'
WHERE NOT EXISTS (SELECT 1 FROM companies WHERE name = 'Acme Manufacturing Private Limited');
