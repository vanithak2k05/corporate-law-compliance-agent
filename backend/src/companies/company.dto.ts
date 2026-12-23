import { PartialType } from '@nestjs/swagger';
import { Type } from 'class-transformer';
import {
  IsBoolean,
  IsDateString,
  IsIn,
  IsInt,
  IsNumber,
  IsOptional,
  IsString,
  Length,
  Min,
} from 'class-validator';
import { CompanyType } from './company.entity';

export const COMPANY_TYPES: CompanyType[] = [
  'private_limited',
  'public_limited',
  'listed_public',
  'opc',
  'llp',
  'section_8',
  'partnership',
];

/**
 * Note what is NOT done here: no defaulting of absent monetary fields to
 * zero. A missing turnover must reach the rules engine as null so it can
 * return "conditional" instead of silently deciding "below threshold".
 */
export class CreateCompanyDto {
  @IsString()
  @Length(1, 300)
  name: string;

  @IsOptional() @IsString() @Length(0, 30)
  cin?: string;

  @IsIn(COMPANY_TYPES)
  companyType: CompanyType;

  @IsOptional() @IsBoolean()
  isListed?: boolean;

  @IsOptional() @IsString()
  industry?: string;

  @IsOptional() @Type(() => Number) @IsNumber() @Min(0)
  turnoverInrCr?: number;

  @IsOptional() @Type(() => Number) @IsNumber() @Min(0)
  paidUpCapitalInrCr?: number;

  @IsOptional() @Type(() => Number) @IsNumber()
  netWorthInrCr?: number;

  @IsOptional() @Type(() => Number) @IsNumber()
  netProfitInrCr?: number;

  @IsOptional() @Type(() => Number) @IsNumber() @Min(0)
  borrowingsInrCr?: number;

  @IsOptional() @Type(() => Number) @IsNumber() @Min(0)
  depositsInrCr?: number;

  @IsOptional() @Type(() => Number) @IsInt() @Min(0)
  employeeCount?: number;

  @IsOptional() @Type(() => Number) @IsInt() @Min(0)
  womenEmployeeCount?: number;

  @IsOptional() @Type(() => Number) @IsInt() @Min(0)
  contractWorkerCount?: number;

  @IsOptional() @IsBoolean()
  hasSubsidiary?: boolean;

  @IsOptional() @IsBoolean()
  isSubsidiary?: boolean;

  @IsOptional() @IsBoolean()
  hasForeignInvestment?: boolean;

  @IsOptional() @IsBoolean()
  usesPowerInMfg?: boolean;

  @IsOptional() @IsString()
  state?: string;

  @IsOptional() @IsDateString()
  incorporationDate?: string;

  @IsOptional() @IsString()
  financialYearEnd?: string;

  @IsOptional() @IsString()
  notes?: string;
}

export class UpdateCompanyDto extends PartialType(CreateCompanyDto) {}
