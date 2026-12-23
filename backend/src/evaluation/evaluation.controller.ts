import { Body, Controller, Get, Param, ParseUUIDPipe, Post } from '@nestjs/common';
import { ApiTags } from '@nestjs/swagger';
import { IsArray, IsOptional, IsString } from 'class-validator';
import { EvaluationService } from './evaluation.service';

class RunEvaluationDto {
  @IsOptional() @IsString()
  label?: string;

  /** Optional subset of benchmark case ids, e.g. ["C01","C05"]. */
  @IsOptional() @IsArray()
  caseIds?: string[];
}

@ApiTags('evaluation')
@Controller('evaluation')
export class EvaluationController {
  constructor(private readonly service: EvaluationService) {}

  @Get('benchmark')
  benchmark() {
    return this.service.benchmark();
  }

  @Get('runs')
  listRuns() {
    return this.service.listRuns();
  }

  @Get('latest')
  latest() {
    return this.service.latest();
  }

  @Get('runs/:id')
  getRun(@Param('id', ParseUUIDPipe) id: string) {
    return this.service.getRun(id);
  }

  @Post('run')
  run(@Body() dto: RunEvaluationDto) {
    return this.service.run(dto.label, dto.caseIds);
  }
}
