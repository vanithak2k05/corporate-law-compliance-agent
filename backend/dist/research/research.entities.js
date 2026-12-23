"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
var __metadata = (this && this.__metadata) || function (k, v) {
    if (typeof Reflect === "object" && typeof Reflect.metadata === "function") return Reflect.metadata(k, v);
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.Citation = exports.SummaryClaim = exports.Finding = exports.EvidenceChunk = exports.Source = exports.ResearchRun = void 0;
const typeorm_1 = require("typeorm");
const numeric = {
    to: (v) => v,
    from: (v) => (v === null || v === undefined ? null : Number(v)),
};
let ResearchRun = class ResearchRun {
    id;
    companyId;
    companySnapshot;
    query;
    status;
    understanding;
    trace;
    executiveSummary;
    uncertaintyNotes;
    missingInformation;
    warnings;
    errorMessage;
    llmProvider;
    searchProvider;
    latencyMs;
    promptTokens;
    completionTokens;
    costUsd;
    createdAt;
    completedAt;
};
exports.ResearchRun = ResearchRun;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], ResearchRun.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'company_id', type: 'uuid', nullable: true }),
    __metadata("design:type", String)
], ResearchRun.prototype, "companyId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'company_snapshot', type: 'jsonb', nullable: true }),
    __metadata("design:type", Object)
], ResearchRun.prototype, "companySnapshot", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], ResearchRun.prototype, "query", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', default: 'pending' }),
    __metadata("design:type", String)
], ResearchRun.prototype, "status", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'jsonb', nullable: true }),
    __metadata("design:type", Object)
], ResearchRun.prototype, "understanding", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'jsonb', nullable: true }),
    __metadata("design:type", Array)
], ResearchRun.prototype, "trace", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'executive_summary', type: 'text', nullable: true }),
    __metadata("design:type", String)
], ResearchRun.prototype, "executiveSummary", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'uncertainty_notes', type: 'jsonb', default: () => "'[]'::jsonb" }),
    __metadata("design:type", Array)
], ResearchRun.prototype, "uncertaintyNotes", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'missing_information', type: 'jsonb', default: () => "'[]'::jsonb" }),
    __metadata("design:type", Array)
], ResearchRun.prototype, "missingInformation", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'jsonb', default: () => "'[]'::jsonb" }),
    __metadata("design:type", Array)
], ResearchRun.prototype, "warnings", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'error_message', type: 'text', nullable: true }),
    __metadata("design:type", String)
], ResearchRun.prototype, "errorMessage", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'llm_provider', type: 'text', nullable: true }),
    __metadata("design:type", String)
], ResearchRun.prototype, "llmProvider", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'search_provider', type: 'text', nullable: true }),
    __metadata("design:type", String)
], ResearchRun.prototype, "searchProvider", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'latency_ms', type: 'int', nullable: true }),
    __metadata("design:type", Number)
], ResearchRun.prototype, "latencyMs", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'prompt_tokens', type: 'int', default: 0 }),
    __metadata("design:type", Number)
], ResearchRun.prototype, "promptTokens", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'completion_tokens', type: 'int', default: 0 }),
    __metadata("design:type", Number)
], ResearchRun.prototype, "completionTokens", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'cost_usd', type: 'numeric', precision: 12, scale: 6, default: 0, transformer: numeric }),
    __metadata("design:type", Number)
], ResearchRun.prototype, "costUsd", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'created_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], ResearchRun.prototype, "createdAt", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'completed_at', type: 'timestamptz', nullable: true }),
    __metadata("design:type", Date)
], ResearchRun.prototype, "completedAt", void 0);
exports.ResearchRun = ResearchRun = __decorate([
    (0, typeorm_1.Entity)('research_runs')
], ResearchRun);
let Source = class Source {
    id;
    runId;
    url;
    domain;
    title;
    publisher;
    authorityTier;
    authorityScore;
    retrievedAt;
    publishedAt;
    effectiveDate;
    isStale;
    rawExcerpt;
    createdAt;
};
exports.Source = Source;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], Source.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'run_id', type: 'uuid' }),
    __metadata("design:type", String)
], Source.prototype, "runId", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], Source.prototype, "url", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Source.prototype, "domain", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Source.prototype, "title", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Source.prototype, "publisher", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'authority_tier', type: 'text', default: 'secondary' }),
    __metadata("design:type", String)
], Source.prototype, "authorityTier", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'authority_score', type: 'numeric', precision: 4, scale: 3, default: 0, transformer: numeric }),
    __metadata("design:type", Number)
], Source.prototype, "authorityScore", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'retrieved_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], Source.prototype, "retrievedAt", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'published_at', type: 'date', nullable: true }),
    __metadata("design:type", String)
], Source.prototype, "publishedAt", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'effective_date', type: 'date', nullable: true }),
    __metadata("design:type", String)
], Source.prototype, "effectiveDate", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'is_stale', type: 'boolean', default: false }),
    __metadata("design:type", Boolean)
], Source.prototype, "isStale", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'raw_excerpt', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Source.prototype, "rawExcerpt", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'created_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], Source.prototype, "createdAt", void 0);
exports.Source = Source = __decorate([
    (0, typeorm_1.Entity)('sources')
], Source);
let EvidenceChunk = class EvidenceChunk {
    id;
    runId;
    sourceId;
    ref;
    text;
    actName;
    sectionRef;
    retrievalScore;
    rerankScore;
    sectionVerified;
    verificationNote;
    createdAt;
    source;
};
exports.EvidenceChunk = EvidenceChunk;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'run_id', type: 'uuid' }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "runId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'source_id', type: 'uuid' }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "sourceId", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "ref", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "text", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'act_name', type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "actName", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'section_ref', type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "sectionRef", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'retrieval_score', type: 'numeric', precision: 6, scale: 4, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], EvidenceChunk.prototype, "retrievalScore", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'rerank_score', type: 'numeric', precision: 6, scale: 4, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], EvidenceChunk.prototype, "rerankScore", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'section_verified', type: 'boolean', default: false }),
    __metadata("design:type", Boolean)
], EvidenceChunk.prototype, "sectionVerified", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'verification_note', type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvidenceChunk.prototype, "verificationNote", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'created_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], EvidenceChunk.prototype, "createdAt", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => Source, { onDelete: 'CASCADE' }),
    (0, typeorm_1.JoinColumn)({ name: 'source_id' }),
    __metadata("design:type", Source)
], EvidenceChunk.prototype, "source", void 0);
exports.EvidenceChunk = EvidenceChunk = __decorate([
    (0, typeorm_1.Entity)('evidence_chunks')
], EvidenceChunk);
let Finding = class Finding {
    id;
    runId;
    actName;
    sectionRef;
    ruleRef;
    status;
    companyFactor;
    reason;
    thresholdText;
    thresholdJson;
    complianceRequirement;
    dueDateText;
    effectiveDate;
    statutoryText;
    aiInterpretation;
    missingInformation;
    confidence;
    decidedBy;
    conflictNote;
    displayOrder;
    createdAt;
};
exports.Finding = Finding;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], Finding.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'run_id', type: 'uuid' }),
    __metadata("design:type", String)
], Finding.prototype, "runId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'act_name', type: 'text' }),
    __metadata("design:type", String)
], Finding.prototype, "actName", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'section_ref', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "sectionRef", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'rule_ref', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "ruleRef", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], Finding.prototype, "status", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'company_factor', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "companyFactor", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "reason", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'threshold_text', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "thresholdText", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'threshold_json', type: 'jsonb', nullable: true }),
    __metadata("design:type", Object)
], Finding.prototype, "thresholdJson", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'compliance_requirement', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "complianceRequirement", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'due_date_text', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "dueDateText", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'effective_date', type: 'date', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "effectiveDate", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'statutory_text', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "statutoryText", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'ai_interpretation', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "aiInterpretation", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'missing_information', type: 'jsonb', default: () => "'[]'::jsonb" }),
    __metadata("design:type", Array)
], Finding.prototype, "missingInformation", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'numeric', precision: 4, scale: 3, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Finding.prototype, "confidence", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'decided_by', type: 'text', default: 'rules_engine' }),
    __metadata("design:type", String)
], Finding.prototype, "decidedBy", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'conflict_note', type: 'text', nullable: true }),
    __metadata("design:type", String)
], Finding.prototype, "conflictNote", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'display_order', type: 'int', default: 0 }),
    __metadata("design:type", Number)
], Finding.prototype, "displayOrder", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'created_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], Finding.prototype, "createdAt", void 0);
exports.Finding = Finding = __decorate([
    (0, typeorm_1.Entity)('findings')
], Finding);
let SummaryClaim = class SummaryClaim {
    id;
    runId;
    section;
    text;
    claimKind;
    isSupported;
    supportScore;
    flaggedReason;
    displayOrder;
};
exports.SummaryClaim = SummaryClaim;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], SummaryClaim.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'run_id', type: 'uuid' }),
    __metadata("design:type", String)
], SummaryClaim.prototype, "runId", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], SummaryClaim.prototype, "section", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], SummaryClaim.prototype, "text", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'claim_kind', type: 'text', default: 'statutory' }),
    __metadata("design:type", String)
], SummaryClaim.prototype, "claimKind", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'is_supported', type: 'boolean', default: false }),
    __metadata("design:type", Boolean)
], SummaryClaim.prototype, "isSupported", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'support_score', type: 'numeric', precision: 4, scale: 3, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], SummaryClaim.prototype, "supportScore", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'flagged_reason', type: 'text', nullable: true }),
    __metadata("design:type", String)
], SummaryClaim.prototype, "flaggedReason", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'display_order', type: 'int', default: 0 }),
    __metadata("design:type", Number)
], SummaryClaim.prototype, "displayOrder", void 0);
exports.SummaryClaim = SummaryClaim = __decorate([
    (0, typeorm_1.Entity)('summary_claims')
], SummaryClaim);
let Citation = class Citation {
    id;
    runId;
    claimId;
    findingId;
    chunkId;
    isValid;
    score;
};
exports.Citation = Citation;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], Citation.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'run_id', type: 'uuid' }),
    __metadata("design:type", String)
], Citation.prototype, "runId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'claim_id', type: 'uuid', nullable: true }),
    __metadata("design:type", String)
], Citation.prototype, "claimId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'finding_id', type: 'uuid', nullable: true }),
    __metadata("design:type", String)
], Citation.prototype, "findingId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'chunk_id', type: 'uuid' }),
    __metadata("design:type", String)
], Citation.prototype, "chunkId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'is_valid', type: 'boolean', default: false }),
    __metadata("design:type", Boolean)
], Citation.prototype, "isValid", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'numeric', precision: 4, scale: 3, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Citation.prototype, "score", void 0);
exports.Citation = Citation = __decorate([
    (0, typeorm_1.Entity)('citations')
], Citation);
//# sourceMappingURL=research.entities.js.map