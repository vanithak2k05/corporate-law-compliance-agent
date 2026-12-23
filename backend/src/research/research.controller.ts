import { Body, Controller, Get, Param, ParseUUIDPipe, Post, Query } from '@nestjs/common';
import { ApiTags } from '@nestjs/swagger';
import { AgentClient } from '../common/agent.client';
import { CreateResearchDto } from './research.dto';
import { ResearchService } from './research.service';

@ApiTags('research')
@Controller('research')
export class ResearchController {
  constructor(
    private readonly service: ResearchService,
    private readonly agent: AgentClient,
  ) {}

  /** Run the multi-agent workflow and persist the whole evidence graph. */
  @Post()
  create(@Body() dto: CreateResearchDto) {
    return this.service.createRun(dto);
  }

  @Get()
  list(@Query('limit') limit?: string) {
    return this.service.listRuns(limit ? Number(limit) : 50);
  }

  @Get('dashboard')
  dashboard() {
    return this.service.dashboard();
  }

  /** The cached statutory index, for the Source Viewer screen. */
  @Get('corpus')
  corpus() {
    return this.agent.corpus();
  }

  @Get(':id')
  getOne(@Param('id', ParseUUIDPipe) id: string) {
    return this.service.getRun(id);
  }
}
