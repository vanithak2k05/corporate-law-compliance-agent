import { Injectable, Logger, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { AgentClient } from '../common/agent.client';
import { EvalResult, EvalRun } from './evaluation.entities';

@Injectable()
export class EvaluationService {
  private readonly logger = new Logger(EvaluationService.name);

  constructor(
    private readonly agent: AgentClient,
    @InjectRepository(EvalRun) private readonly runs: Repository<EvalRun>,
    @InjectRepository(EvalResult) private readonly results: Repository<EvalResult>,
  ) {}

  benchmark() {
    return this.agent.benchmarkCases();
  }

  /**
   * Execute the benchmark in the agent service and persist the report.
   * The run row is written first with status `running` so a long
   * evaluation is visible in the dashboard while it is still going.
   */
  async run(label?: string, caseIds?: string[]) {
    const row = await this.runs.save(
      this.runs.create({ label: label ?? 'benchmark', status: 'running' }),
    );

    try {
      const report = await this.agent.runEvaluation({ label, case_ids: caseIds });
      const providers = (report.providers ?? {}) as Record<string, string>;
      const metrics = (report.metrics ?? {}) as Record<string, any>;
      const results = (report.results ?? []) as any[];

      row.datasetVersion = String(report.dataset_version ?? '');
      row.llmProvider = providers.llm_provider ?? null;
      row.searchProvider = providers.search_provider ?? null;
      row.totalQueries = Number(metrics.total_queries ?? results.length);
      row.metrics = metrics;
      row.status = 'completed';
      row.finishedAt = new Date();
      await this.runs.save(row);

      for (const result of results) {
        await this.results.save(
          this.results.create({
            evalRunId: row.id,
            caseId: result.case_id,
            scenario: result.scenario ?? null,
            query: result.query,
            runId: result.run_id ?? null,
            passed: Boolean(result.passed),
            metrics: result.metrics ?? null,
            diagnostics: result.diagnostics ?? null,
          }),
        );
      }
      return this.getRun(row.id);
    } catch (error) {
      this.logger.error(`Evaluation run ${row.id} failed: ${(error as Error).message}`);
      row.status = 'failed';
      row.finishedAt = new Date();
      await this.runs.save(row);
      throw error;
    }
  }

  listRuns() {
    return this.runs.find({ order: { startedAt: 'DESC' }, take: 50 });
  }

  async getRun(id: string) {
    const run = await this.runs.findOne({ where: { id } });
    if (!run) throw new NotFoundException(`Evaluation run ${id} not found`);
    const results = await this.results.find({
      where: { evalRunId: id },
      order: { caseId: 'ASC' },
    });
    return { ...run, results };
  }

  async latest() {
    const run = await this.runs.findOne({
      where: { status: 'completed' },
      order: { startedAt: 'DESC' },
    });
    return run ? this.getRun(run.id) : null;
  }
}
