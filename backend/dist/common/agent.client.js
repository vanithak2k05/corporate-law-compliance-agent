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
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
var AgentClient_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.AgentClient = void 0;
const common_1 = require("@nestjs/common");
const config_1 = require("@nestjs/config");
const axios_1 = __importDefault(require("axios"));
let AgentClient = AgentClient_1 = class AgentClient {
    config;
    logger = new common_1.Logger(AgentClient_1.name);
    http;
    constructor(config) {
        this.config = config;
        const baseURL = this.config.get('AGENT_SERVICE_URL', 'http://agent:8001');
        const timeout = Number(this.config.get('AGENT_TIMEOUT_MS', '300000'));
        this.http = axios_1.default.create({ baseURL, timeout });
        this.logger.log(`Agent service base URL: ${baseURL}`);
    }
    fail(context, error) {
        const err = error;
        const status = err?.response?.status ?? 502;
        const detail = err?.response?.data?.detail ?? err?.message ?? 'unknown error';
        this.logger.error(`${context} failed: ${JSON.stringify(detail)}`);
        throw new common_1.HttpException({ message: `Agent service ${context} failed`, detail }, status === 422 ? 422 : 502);
    }
    async health() {
        try {
            const { data } = await this.http.get('/health');
            return data;
        }
        catch (error) {
            this.fail('health check', error);
        }
    }
    async config_() {
        try {
            const { data } = await this.http.get('/config');
            return data;
        }
        catch (error) {
            this.fail('config', error);
        }
    }
    async research(payload) {
        try {
            const { data } = await this.http.post('/research', payload);
            return data;
        }
        catch (error) {
            this.fail('research', error);
        }
    }
    async corpus() {
        try {
            const { data } = await this.http.get('/corpus');
            return data;
        }
        catch (error) {
            this.fail('corpus listing', error);
        }
    }
    async benchmarkCases() {
        try {
            const { data } = await this.http.get('/evaluation/benchmark');
            return data;
        }
        catch (error) {
            this.fail('benchmark listing', error);
        }
    }
    async runEvaluation(payload) {
        try {
            const { data } = await this.http.post('/evaluation/run', {
                label: payload.label ?? 'benchmark',
                case_ids: payload.case_ids ?? null,
                run_async: false,
            });
            return data;
        }
        catch (error) {
            this.fail('evaluation run', error);
        }
    }
};
exports.AgentClient = AgentClient;
exports.AgentClient = AgentClient = AgentClient_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [config_1.ConfigService])
], AgentClient);
//# sourceMappingURL=agent.client.js.map