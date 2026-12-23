import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { AgentCompanyProfile } from '../common/agent.client';
import { Company } from './company.entity';
import { CreateCompanyDto, UpdateCompanyDto } from './company.dto';

@Injectable()
export class CompaniesService {
  constructor(
    @InjectRepository(Company)
    private readonly repo: Repository<Company>,
  ) {}

  findAll(): Promise<Company[]> {
    return this.repo.find({ order: { createdAt: 'DESC' } });
  }

  async findOne(id: string): Promise<Company> {
    const company = await this.repo.findOne({ where: { id } });
    if (!company) throw new NotFoundException(`Company ${id} not found`);
    return company;
  }

  create(dto: CreateCompanyDto): Promise<Company> {
    return this.repo.save(this.repo.create(dto as Partial<Company>));
  }

  async update(id: string, dto: UpdateCompanyDto): Promise<Company> {
    const company = await this.findOne(id);
    Object.assign(company, dto);
    return this.repo.save(company);
  }

  async remove(id: string): Promise<void> {
    const result = await this.repo.delete(id);
    if (!result.affected) throw new NotFoundException(`Company ${id} not found`);
  }

  /**
   * Map a stored company to the agent service's profile contract.
   *
   * `?? null` throughout is load-bearing: undefined would be dropped by
   * JSON serialisation and the agent would treat the attribute as absent
   * in a different way than an explicit null. Explicit null is what the
   * tri-state rules engine reads as "not supplied".
   */
  static toAgentProfile(company: Company): AgentCompanyProfile {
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
}
