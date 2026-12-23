import { Controller, Get } from '@nestjs/common';
import { ApiTags } from '@nestjs/swagger';
import { InjectDataSource } from '@nestjs/typeorm';
import { DataSource } from 'typeorm';
import { AgentClient } from '../common/agent.client';

@ApiTags('health')
@Controller('health')
export class HealthController {
  constructor(
    @InjectDataSource() private readonly dataSource: DataSource,
    private readonly agent: AgentClient,
  ) {}

  @Get()
  async health() {
    const out: Record<string, unknown> = {
      status: 'ok',
      service: 'backend',
      time: new Date().toISOString(),
    };

    try {
      await this.dataSource.query('SELECT 1');
      out.database = 'ok';
    } catch (error) {
      out.database = `error: ${(error as Error).message}`;
      out.status = 'degraded';
    }

    try {
      out.agent = await this.agent.health();
    } catch (error) {
      out.agent = `unreachable: ${(error as Error).message}`;
      out.status = 'degraded';
    }

    return out;
  }

  @Get('config')
  async config() {
    return this.agent.config_();
  }
}
