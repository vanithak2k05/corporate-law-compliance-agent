import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryGeneratedColumn,
  UpdateDateColumn,
} from 'typeorm';

/**
 * Mirrors the `companies` table in db/init.sql.
 *
 * Monetary columns are `numeric` in PostgreSQL, which the pg driver
 * returns as strings to avoid float precision loss. The transformer
 * converts them back to numbers on read so the agent service receives
 * real numbers and the rules engine never has to parse a string.
 *
 * `null` genuinely means "not supplied" and is never coerced to 0 -
 * the whole conditional-applicability path depends on that distinction.
 */
const numeric = {
  to: (value: number | null) => value,
  from: (value: string | null) => (value === null || value === undefined ? null : Number(value)),
};

export type CompanyType =
  | 'private_limited'
  | 'public_limited'
  | 'listed_public'
  | 'opc'
  | 'llp'
  | 'section_8'
  | 'partnership';

@Entity('companies')
export class Company {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Index()
  @Column({ type: 'text' })
  name: string;

  @Column({ type: 'text', nullable: true })
  cin: string | null;

  @Column({ name: 'company_type', type: 'text' })
  companyType: CompanyType;

  @Column({ name: 'is_listed', type: 'boolean', default: false })
  isListed: boolean;

  @Column({ type: 'text', nullable: true })
  industry: string | null;

  @Column({ name: 'turnover_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric })
  turnoverInrCr: number | null;

  @Column({ name: 'paid_up_capital_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric })
  paidUpCapitalInrCr: number | null;

  @Column({ name: 'net_worth_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric })
  netWorthInrCr: number | null;

  @Column({ name: 'net_profit_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric })
  netProfitInrCr: number | null;

  @Column({ name: 'borrowings_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric })
  borrowingsInrCr: number | null;

  @Column({ name: 'deposits_inr_cr', type: 'numeric', precision: 16, scale: 2, nullable: true, transformer: numeric })
  depositsInrCr: number | null;

  @Column({ name: 'employee_count', type: 'int', nullable: true })
  employeeCount: number | null;

  @Column({ name: 'women_employee_count', type: 'int', nullable: true })
  womenEmployeeCount: number | null;

  @Column({ name: 'contract_worker_count', type: 'int', nullable: true })
  contractWorkerCount: number | null;

  @Column({ name: 'has_subsidiary', type: 'boolean', nullable: true })
  hasSubsidiary: boolean | null;

  @Column({ name: 'is_subsidiary', type: 'boolean', nullable: true })
  isSubsidiary: boolean | null;

  @Column({ name: 'has_foreign_investment', type: 'boolean', nullable: true })
  hasForeignInvestment: boolean | null;

  @Column({ name: 'uses_power_in_mfg', type: 'boolean', nullable: true })
  usesPowerInMfg: boolean | null;

  @Column({ type: 'text', nullable: true })
  state: string | null;

  @Column({ name: 'incorporation_date', type: 'date', nullable: true })
  incorporationDate: string | null;

  @Column({ name: 'financial_year_end', type: 'text', nullable: true, default: '31-03' })
  financialYearEnd: string | null;

  @Column({ type: 'text', nullable: true })
  notes: string | null;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt: Date;
}
