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
var EvaluationService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.EvaluationService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const agent_client_1 = require("../common/agent.client");
const evaluation_entities_1 = require("./evaluation.entities");
let EvaluationService = EvaluationService_1 = class EvaluationService {
    agent;
    runs;
    results;
    logger = new common_1.Logger(EvaluationService_1.name);
    constructor(agent, runs, results) {
        this.agent = agent;
        this.runs = runs;
        this.results = results;
    }
    benchmark() {
        return this.agent.benchmarkCases();
    }
    async run(label, caseIds) {
        const row = await this.runs.save(this.runs.create({ label: label ?? 'benchmark', status: 'running' }));
        try {
            const report = await this.agent.runEvaluation({ label, case_ids: caseIds });
            const providers = (report.providers ?? {});
            const metrics = (report.metrics ?? {});
            const results = (report.results ?? []);
            row.datasetVersion = String(report.dataset_version ?? '');
            row.llmProvider = providers.llm_provider ?? null;
            row.searchProvider = providers.search_provider ?? null;
            row.totalQueries = Number(metrics.total_queries ?? results.length);
            row.metrics = metrics;
            row.status = 'completed';
            row.finishedAt = new Date();
            await this.runs.save(row);
            for (const result of results) {
                await this.results.save(this.results.create({
                    evalRunId: row.id,
                    caseId: result.case_id,
                    scenario: result.scenario ?? null,
                    query: result.query,
                    runId: result.run_id ?? null,
                    passed: Boolean(result.passed),
                    metrics: result.metrics ?? null,
                    diagnostics: result.diagnostics ?? null,
                }));
            }
            return this.getRun(row.id);
        }
        catch (error) {
            this.logger.error(`Evaluation run ${row.id} failed: ${error.message}`);
            row.status = 'failed';
            row.finishedAt = new Date();
            await this.runs.save(row);
            throw error;
        }
    }
    listRuns() {
        return this.runs.find({ order: { startedAt: 'DESC' }, take: 50 });
    }
    async getRun(id) {
        const run = await this.runs.findOne({ where: { id } });
        if (!run)
            throw new common_1.NotFoundException(`Evaluation run ${id} not found`);
        const results = await this.results.find({
            where: { evalRunId: id },
            order: { caseId: 'ASC' },
        });
        return { ...run, results };
    }
    async latest() {
        const run = await this.runs.findOne({
            where: { status: 'completed' },
            order: { startedAt: 'DESC' },
        });
        return run ? this.getRun(run.id) : null;
    }
};
exports.EvaluationService = EvaluationService;
exports.EvaluationService = EvaluationService = EvaluationService_1 = __decorate([
    (0, common_1.Injectable)(),
    __param(1, (0, typeorm_1.InjectRepository)(evaluation_entities_1.EvalRun)),
    __param(2, (0, typeorm_1.InjectRepository)(evaluation_entities_1.EvalResult)),
    __metadata("design:paramtypes", [agent_client_1.AgentClient,
        typeorm_2.Repository,
        typeorm_2.Repository])
], EvaluationService);
//# sourceMappingURL=evaluation.service.js.map