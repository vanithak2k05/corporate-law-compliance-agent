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
Object.defineProperty(exports, "__esModule", { value: true });
exports.CompaniesService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const typeorm_2 = require("typeorm");
const company_entity_1 = require("./company.entity");
let CompaniesService = class CompaniesService {
    repo;
    constructor(repo) {
        this.repo = repo;
    }
    findAll() {
        return this.repo.find({ order: { createdAt: 'DESC' } });
    }
    async findOne(id) {
        const company = await this.repo.findOne({ where: { id } });
        if (!company)
            throw new common_1.NotFoundException(`Company ${id} not found`);
        return company;
    }
    create(dto) {
        return this.repo.save(this.repo.create(dto));
    }
    async update(id, dto) {
        const company = await this.findOne(id);
        Object.assign(company, dto);
        return this.repo.save(company);
    }
    async remove(id) {
        const result = await this.repo.delete(id);
        if (!result.affected)
            throw new common_1.NotFoundException(`Company ${id} not found`);
    }
    static toAgentProfile(company) {
        return {
            id: company.id,
            name: company.name,
            cin: company.cin ?? null,
            company_type: company.companyType,
            is_listed: company.isListed ?? false,
            industry: company.industry ?? null,
            turnover_inr_cr: company.turnoverInrCr ?? null,
            paid_up_capital_inr_cr: company.paidUpCapitalInrCr ?? null,
            net_worth_inr_cr: company.netWorthInrCr ?? null,
            net_profit_inr_cr: company.netProfitInrCr ?? null,
            borrowings_inr_cr: company.borrowingsInrCr ?? null,
            deposits_inr_cr: company.depositsInrCr ?? null,
            employee_count: company.employeeCount ?? null,
            women_employee_count: company.womenEmployeeCount ?? null,
            contract_worker_count: company.contractWorkerCount ?? null,
            has_subsidiary: company.hasSubsidiary ?? null,
            is_subsidiary: company.isSubsidiary ?? null,
            has_foreign_investment: company.hasForeignInvestment ?? null,
            uses_power_in_mfg: company.usesPowerInMfg ?? null,
            state: company.state ?? null,
            incorporation_date: company.incorporationDate ?? null,
            financial_year_end: company.financialYearEnd ?? null,
            notes: company.notes ?? null,
        };
    }
};
exports.CompaniesService = CompaniesService;
exports.CompaniesService = CompaniesService = __decorate([
    (0, common_1.Injectable)(),
    __param(0, (0, typeorm_1.InjectRepository)(company_entity_1.Company)),
    __metadata("design:paramtypes", [typeorm_2.Repository])
], CompaniesService);
//# sourceMappingURL=companies.service.js.map