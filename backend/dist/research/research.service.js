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
var __param = (this && this.__param) || function (paramIndex, decorator) {
    return function (target, key) { decorator(target, key, paramIndex); }
};
var ResearchService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.ResearchService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const agent_client_1 = require("../common/agent.client");
const companies_service_1 = require("../companies/companies.service");
const company_entity_1 = require("../companies/company.entity");
const research_entities_1 = require("./research.entities");
let ResearchService = ResearchService_1 = class ResearchService {
    agent;
    dataSource;
    runs;
    sources;
    chunks;
    findings;
    claims;
    citations;
    companies;
    logger = new common_1.Logger(ResearchService_1.name);
    constructor(agent, dataSource, runs, sources, chunks, findings, claims, citations, companies) {
        this.agent = agent;
        this.dataSource = dataSource;
        this.runs = runs;
        this.sources = sources;
        this.chunks = chunks;
        this.findings = findings;
        this.claims = claims;
        this.citations = citations;
        this.companies = companies;
    }
    async createRun(dto) {
        let company = null;
        if (dto.companyId) {
            company = await this.companies.findOne({ where: { id: dto.companyId } });
            if (!company)
                throw new common_1.NotFoundException(`Company ${dto.companyId} not found`);
        }
        const profile = company
            ? companies_service_1.CompaniesService.toAgentProfile(company)
            : (dto.company ?? null);
        const response = await this.agent.research({
            query: dto.query,
            company: profile,
            top_k: dto.topK,
        });
        await this.persist(response, company?.id ?? null, profile);
        return this.getRun(response.run_id);
    }
    async persist(response, companyId, profile) {
        await this.dataSource.transaction(async (manager) => {
            const providers = response.providers ?? {};
            await manager.getRepository(research_entities_1.ResearchRun).save(manager.getRepository(research_entities_1.ResearchRun).create({
                id: response.run_id,
                companyId,
                companySnapshot: profile ?? null,
                query: response.query,
                status: response.status,
                understanding: response.understanding ?? null,
                trace: response.trace ?? [],
                executiveSummary: response.summary?.executive_summary ?? null,
                uncertaintyNotes: response.summary?.uncertainty_notes ?? [],
                missingInformation: response.summary?.missing_information ?? [],
                warnings: response.warnings ?? [],
                errorMessage: response.error_message ?? null,
                llmProvider: String(providers.llm_provider ?? ''),
                searchProvider: String(providers.search_provider ?? ''),
                latencyMs: response.usage?.latency_ms ?? null,
                promptTokens: response.usage?.prompt_tokens ?? 0,
                completionTokens: response.usage?.completion_tokens ?? 0,
                costUsd: response.usage?.cost_usd ?? 0,
                completedAt: new Date(),
            }));
            const sourceRepo = manager.getRepository(research_entities_1.Source);
            for (const source of response.sources ?? []) {
                await sourceRepo.save(sourceRepo.create({
                    id: source.id,
                    runId: response.run_id,
                    url: source.url,
                    domain: source.domain ?? null,
                    title: source.title ?? null,
                    publisher: source.publisher ?? null,
                    authorityTier: source.authority_tier ?? 'secondary',
                    authorityScore: source.authority_score ?? 0,
                    retrievedAt: new Date(source.retrieved_at),
                    publishedAt: source.published_at ?? null,
                    effectiveDate: source.effective_date ?? null,
                    isStale: Boolean(source.is_stale),
                    rawExcerpt: source.raw_excerpt ?? null,
                }));
            }
            const chunkRepo = manager.getRepository(research_entities_1.EvidenceChunk);
            const chunkIdByRef = new Map();
            for (const chunk of response.evidence ?? []) {
                const saved = await chunkRepo.save(chunkRepo.create({
                    runId: response.run_id,
                    sourceId: chunk.source_id,
                    ref: chunk.ref,
                    text: chunk.text,
                    actName: chunk.act_name ?? null,
                    sectionRef: chunk.section_ref ?? null,
                    retrievalScore: chunk.retrieval_score ?? null,
                    rerankScore: chunk.rerank_score ?? null,
                    sectionVerified: Boolean(chunk.section_verified),
                    verificationNote: chunk.verification_note ?? null,
                }));
                chunkIdByRef.set(chunk.ref, saved.id);
            }
            const findingRepo = manager.getRepository(research_entities_1.Finding);
            const citationRepo = manager.getRepository(research_entities_1.Citation);
            let order = 0;
            for (const finding of response.findings ?? []) {
                const saved = await findingRepo.save(findingRepo.create({
                    runId: response.run_id,
                    actName: finding.act_name,
                    sectionRef: finding.section_ref ?? null,
                    ruleRef: finding.rule_ref ?? null,
                    status: finding.status,
                    companyFactor: finding.company_factor ?? null,
                    reason: finding.reason ?? null,
                    thresholdText: finding.threshold_text ?? null,
                    thresholdJson: finding.threshold_json ?? null,
                    complianceRequirement: finding.compliance_requirement ?? null,
                    dueDateText: finding.due_date_text ?? null,
                    effectiveDate: finding.effective_date ?? null,
                    statutoryText: finding.statutory_text ?? null,
                    aiInterpretation: finding.ai_interpretation ?? null,
                    missingInformation: finding.missing_information ?? [],
                    confidence: finding.confidence ?? null,
                    decidedBy: finding.decided_by ?? 'rules_engine',
                    conflictNote: finding.conflict_note ?? null,
                    displayOrder: order++,
                }));
                for (const ref of finding.citations ?? []) {
                    const chunkId = chunkIdByRef.get(ref);
                    if (!chunkId)
                        continue;
                    await citationRepo.save(citationRepo.create({
                        runId: response.run_id,
                        findingId: saved.id,
                        chunkId,
                        isValid: true,
                        score: finding.confidence ?? null,
                    }));
                }
            }
            const claimRepo = manager.getRepository(research_entities_1.SummaryClaim);
            const summary = response.summary ?? {};
            const claimList = summary.claims ?? [];
            order = 0;
            for (const claim of claimList) {
                const saved = await claimRepo.save(claimRepo.create({
                    runId: response.run_id,
                    section: claim.section,
                    text: claim.text,
                    claimKind: claim.claim_kind ?? 'statutory',
                    isSupported: Boolean(claim.is_supported),
                    supportScore: claim.support_score ?? null,
                    flaggedReason: claim.flagged_reason ?? null,
                    displayOrder: order++,
                }));
                for (const ref of claim.citations ?? []) {
                    const chunkId = chunkIdByRef.get(ref);
                    if (!chunkId)
                        continue;
                    await citationRepo.save(citationRepo.create({
                        runId: response.run_id,
                        claimId: saved.id,
                        chunkId,
                        isValid: Boolean(claim.is_supported),
                        score: claim.support_score ?? null,
                    }));
                }
            }
        });
    }
    async listRuns(limit = 50) {
        return this.runs.find({ order: { createdAt: 'DESC' }, take: limit });
    }
    async getRun(id) {
        const run = await this.runs.findOne({ where: { id } });
        if (!run)
            throw new common_1.NotFoundException(`Research run ${id} not found`);
        const [sources, chunks, findings, claims, citations] = await Promise.all([
            this.sources.find({ where: { runId: id } }),
            this.chunks.find({ where: { runId: id }, order: { ref: 'ASC' } }),
            this.findings.find({ where: { runId: id }, order: { displayOrder: 'ASC' } }),
            this.claims.find({ where: { runId: id }, order: { displayOrder: 'ASC' } }),
            this.citations.find({ where: { runId: id } }),
        ]);
        const chunkById = new Map(chunks.map((c) => [c.id, c]));
        const sourceById = new Map(sources.map((s) => [s.id, s]));
        const refsFor = (predicate) => citations
            .filter(predicate)
            .map((c) => chunkById.get(c.chunkId)?.ref)
            .filter((ref) => Boolean(ref));
        return {
            ...run,
            sources,
            evidence: chunks.map((chunk) => ({
                ...chunk,
                source: sourceById.get(chunk.sourceId) ?? null,
            })),
            findings: findings.map((finding) => ({
                ...finding,
                citations: refsFor((c) => c.findingId === finding.id),
            })),
            summary: {
                executiveSummary: run.executiveSummary,
                uncertaintyNotes: run.uncertaintyNotes ?? [],
                missingInformation: run.missingInformation ?? [],
                claims: claims.map((claim) => ({
                    ...claim,
                    citations: refsFor((c) => c.claimId === claim.id),
                })),
            },
            counts: {
                applicable: findings.filter((f) => f.status === 'applicable').length,
                conditional: findings.filter((f) => f.status === 'conditional').length,
                notApplicable: findings.filter((f) => f.status === 'not_applicable').length,
                notEstablished: findings.filter((f) => f.status === 'not_established').length,
                unsupportedClaims: claims.filter((c) => !c.isSupported).length,
                officialSources: sources.filter((s) => s.authorityTier === 'official').length,
            },
        };
    }
    async dashboard() {
        const [runs, totalFindings] = await Promise.all([
            this.runs.find({ order: { createdAt: 'DESC' }, take: 200 }),
            this.findings.count(),
        ]);
        const statusCounts = await this.findings
            .createQueryBuilder('f')
            .select('f.status', 'status')
            .addSelect('COUNT(*)', 'count')
            .groupBy('f.status')
            .getRawMany();
        const completed = runs.filter((r) => r.status === 'completed');
        const avgLatency = completed.length
            ? Math.round(completed.reduce((sum, r) => sum + (r.latencyMs ?? 0), 0) / completed.length)
            : 0;
        return {
            totalRuns: runs.length,
            totalFindings,
            companies: await this.companies.count(),
            avgLatencyMs: avgLatency,
            totalCostUsd: Number(runs.reduce((sum, r) => sum + Number(r.costUsd ?? 0), 0).toFixed(6)),
            statusBreakdown: statusCounts.reduce((acc, row) => {
                acc[row.status] = Number(row.count);
                return acc;
            }, {}),
            runStatusBreakdown: runs.reduce((acc, run) => {
                acc[run.status] = (acc[run.status] ?? 0) + 1;
                return acc;
            }, {}),
            recentRuns: runs.slice(0, 8).map((r) => ({
                id: r.id,
                query: r.query,
                status: r.status,
                createdAt: r.createdAt,
                latencyMs: r.latencyMs,
            })),
        };
    }
};
exports.ResearchService = ResearchService;
exports.ResearchService = ResearchService = ResearchService_1 = __decorate([
    (0, common_1.Injectable)(),
    __param(2, (0, typeorm_1.InjectRepository)(research_entities_1.ResearchRun)),
    __param(3, (0, typeorm_1.InjectRepository)(research_entities_1.Source)),
    __param(4, (0, typeorm_1.InjectRepository)(research_entities_1.EvidenceChunk)),
    __param(5, (0, typeorm_1.InjectRepository)(research_entities_1.Finding)),
    __param(6, (0, typeorm_1.InjectRepository)(research_entities_1.SummaryClaim)),
    __param(7, (0, typeorm_1.InjectRepository)(research_entities_1.Citation)),
    __param(8, (0, typeorm_1.InjectRepository)(company_entity_1.Company)),
    __metadata("design:paramtypes", [agent_client_1.AgentClient,
        typeorm_2.DataSource,
        typeorm_2.Repository,
        typeorm_2.Repository,
        typeorm_2.Repository,
        typeorm_2.Repository,
        typeorm_2.Repository,
        typeorm_2.Repository,
        typeorm_2.Repository])
], ResearchService);
//# sourceMappingURL=research.service.js.map