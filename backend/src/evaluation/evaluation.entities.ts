import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryGeneratedColumn,
} from 'typeorm';

@Entity('eval_runs')
export class EvalRun {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'text', nullable: true })
  label: string | null;

  @Column({ name: 'dataset_version', type: 'text', nullable: true })
  datasetVersion: string | null;

  @Column({ name: 'llm_provider', type: 'text', nullable: true })
  llmProvider: string | null;

  @Column({ name: 'search_provider', type: 'text', nullable: true })
  searchProvider: string | null;

  @Column({ name: 'total_queries', type: 'int', default: 0 })
  totalQueries: number;

  @Column({ type: 'text', default: 'running' })
  status: 'running' | 'completed' | 'failed';

  @Column({ type: 'jsonb', nullable: true })
  metrics: Record<string, unknown> | null;

  @CreateDateColumn({ name: 'started_at', type: 'timestamptz' })
  startedAt: Date;

  @Column({ name: 'finished_at', type: 'timestamptz', nullable: true })
  finishedAt: Date | null;
}

@Entity('eval_results')
export class EvalResult {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Index()
  @Column({ name: 'eval_run_id', type: 'uuid' })
  evalRunId: string;

  @Column({ name: 'case_id', type: 'text' })
  caseId: string;

  @Column({ type: 'text', nullable: true })
  scenario: string | null;

  @Column({ type: 'text' })
  query: string;

  @Column({ name: 'run_id', type: 'uuid', nullable: true })
  runId: string | null;

  @Column({ type: 'boolean', default: false })
  passed: boolean;

  @Column({ type: 'jsonb', nullable: true })
  metrics: Record<string, unknown> | null;

  @Column({ type: 'jsonb', nullable: true })
  diagnostics: Record<string, unknown> | null;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt: Date;
}
