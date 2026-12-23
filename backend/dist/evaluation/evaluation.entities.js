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
exports.EvalResult = exports.EvalRun = void 0;
const typeorm_1 = require("typeorm");
let EvalRun = class EvalRun {
    id;
    label;
    datasetVersion;
    llmProvider;
    searchProvider;
    totalQueries;
    status;
    metrics;
    startedAt;
    finishedAt;
};
exports.EvalRun = EvalRun;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], EvalRun.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvalRun.prototype, "label", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'dataset_version', type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvalRun.prototype, "datasetVersion", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'llm_provider', type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvalRun.prototype, "llmProvider", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'search_provider', type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvalRun.prototype, "searchProvider", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'total_queries', type: 'int', default: 0 }),
    __metadata("design:type", Number)
], EvalRun.prototype, "totalQueries", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', default: 'running' }),
    __metadata("design:type", String)
], EvalRun.prototype, "status", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'jsonb', nullable: true }),
    __metadata("design:type", Object)
], EvalRun.prototype, "metrics", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'started_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], EvalRun.prototype, "startedAt", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'finished_at', type: 'timestamptz', nullable: true }),
    __metadata("design:type", Date)
], EvalRun.prototype, "finishedAt", void 0);
exports.EvalRun = EvalRun = __decorate([
    (0, typeorm_1.Entity)('eval_runs')
], EvalRun);
let EvalResult = class EvalResult {
    id;
    evalRunId;
    caseId;
    scenario;
    query;
    runId;
    passed;
    metrics;
    diagnostics;
    createdAt;
};
exports.EvalResult = EvalResult;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], EvalResult.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ name: 'eval_run_id', type: 'uuid' }),
    __metadata("design:type", String)
], EvalResult.prototype, "evalRunId", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'case_id', type: 'text' }),
    __metadata("design:type", String)
], EvalResult.prototype, "caseId", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], EvalResult.prototype, "scenario", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], EvalResult.prototype, "query", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'run_id', type: 'uuid', nullable: true }),
    __metadata("design:type", String)
], EvalResult.prototype, "runId", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'boolean', default: false }),
    __metadata("design:type", Boolean)
], EvalResult.prototype, "passed", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'jsonb', nullable: true }),
    __metadata("design:type", Object)
], EvalResult.prototype, "metrics", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'jsonb', nullable: true }),
    __metadata("design:type", Object)
], EvalResult.prototype, "diagnostics", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'created_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], EvalResult.prototype, "createdAt", void 0);
exports.EvalResult = EvalResult = __decorate([
    (0, typeorm_1.Entity)('eval_results')
], EvalResult);
//# sourceMappingURL=evaluation.entities.js.map