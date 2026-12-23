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
exports.Company = void 0;
const typeorm_1 = require("typeorm");
const numeric = {
    to: (value) => value,
    from: (value) => (value === null || value === undefined ? null : Number(value)),
};
let Company = class Company {
    id;
    name;
    cin;
    companyType;
    isListed;
    industry;
    turnoverInrCr;
    paidUpCapitalInrCr;
    netWorthInrCr;
    netProfitInrCr;
    borrowingsInrCr;
    depositsInrCr;
    employeeCount;
    womenEmployeeCount;
    contractWorkerCount;
    hasSubsidiary;
    isSubsidiary;
    hasForeignInvestment;
    usesPowerInMfg;
    state;
    incorporationDate;
    financialYearEnd;
    notes;
    createdAt;
    updatedAt;
};
exports.Company = Company;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], Company.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Index)(),
    (0, typeorm_1.Column)({ type: 'text' }),
    __metadata("design:type", String)
], Company.prototype, "name", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Company.prototype, "cin", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'company_type', type: 'text' }),
    __metadata("design:type", String)
], Company.prototype, "companyType", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'is_listed', type: 'boolean', default: false }),
    __metadata("design:type", Boolean)
], Company.prototype, "isListed", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Company.prototype, "industry", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'turnover_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Company.prototype, "turnoverInrCr", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'paid_up_capital_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Company.prototype, "paidUpCapitalInrCr", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'net_worth_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Company.prototype, "netWorthInrCr", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'net_profit_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Company.prototype, "netProfitInrCr", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'borrowings_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Company.prototype, "borrowingsInrCr", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'deposits_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric }),
    __metadata("design:type", Number)
], Company.prototype, "depositsInrCr", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'employee_count', type: 'int', nullable: true }),
    __metadata("design:type", Number)
], Company.prototype, "employeeCount", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'women_employee_count', type: 'int', nullable: true }),
    __metadata("design:type", Number)
], Company.prototype, "womenEmployeeCount", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'contract_worker_count', type: 'int', nullable: true }),
    __metadata("design:type", Number)
], Company.prototype, "contractWorkerCount", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'has_subsidiary', type: 'boolean', nullable: true }),
    __metadata("design:type", Boolean)
], Company.prototype, "hasSubsidiary", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'is_subsidiary', type: 'boolean', nullable: true }),
    __metadata("design:type", Boolean)
], Company.prototype, "isSubsidiary", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'has_foreign_investment', type: 'boolean', nullable: true }),
    __metadata("design:type", Boolean)
], Company.prototype, "hasForeignInvestment", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'uses_power_in_mfg', type: 'boolean', nullable: true }),
    __metadata("design:type", Boolean)
], Company.prototype, "usesPowerInMfg", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Company.prototype, "state", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'incorporation_date', type: 'date', nullable: true }),
    __metadata("design:type", String)
], Company.prototype, "incorporationDate", void 0);
__decorate([
    (0, typeorm_1.Column)({ name: 'financial_year_end', type: 'text', nullable: true, default: '31-03' }),
    __metadata("design:type", String)
], Company.prototype, "financialYearEnd", void 0);
__decorate([
    (0, typeorm_1.Column)({ type: 'text', nullable: true }),
    __metadata("design:type", String)
], Company.prototype, "notes", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)({ name: 'created_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], Company.prototype, "createdAt", void 0);
__decorate([
    (0, typeorm_1.UpdateDateColumn)({ name: 'updated_at', type: 'timestamptz' }),
    __metadata("design:type", Date)
], Company.prototype, "updatedAt", void 0);
exports.Company = Company = __decorate([
    (0, typeorm_1.Entity)('companies')
], Company);
//# sourceMappingURL=company.entity.js.map