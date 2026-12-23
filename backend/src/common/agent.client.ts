import { HttpException, Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import axios, { AxiosInstance } from 'axios';

/**
 * Typed HTTP client for the Python agent service.
 *
 * This is the only place in the backend that knows the agent service
 * exists; every other module depends on this interface, so the agent can
 * be moved, replaced or scaled without touching the rest of the API.
 */

export interface AgentCompanyProfile {
  id?: string;
  name?: string;
  cin?: string | null;
  company_type?: string;
  is_listed?: boolean;
  industry?: string | null;
  turnover_inr_cr?: number | null;
  paid_up_capital_inr_cr?: number | null;
  net_worth_inr_cr?: number | null;
  net_profit_inr_cr?: number | null;
  borrowings_inr_cr?: number | null;
  deposits_inr_cr?: number | null;
  employee_count?: number | null;
  women_employee_count?: number | null;
  contract_worker_count?: number | null;
  has_subsidiary?: boolean | null;
  is_subsidiary?: boolean | null;
  has_foreign_investment?: boolean | null;
  uses_power_in_mfg?: boolean | null;
  state?: string | null;
  incorporation_date?: string | null;
  financial_year_end?: string | null;
  notes?: string | null;
}

export interface AgentResearchResponse {
  run_id: string;
  status: string;
  query: string;
  company: AgentCompanyProfile | null;
  understanding: Record<string, any> | null;
  sources: any[];
  evidence: any[];
  verification: Record<string, any> | null;
  findings: any[];
  summary: Record<string, any> | null;
  warnings: string[];
  error_message: string | null;
  trace: any[];
  usage: {
    prompt_tokens: number;
    completion_tokens: number;
    cost_usd: number;
    latency_ms: number;
  };
  providers: Record<string, any>;
  disclaimer: string;
}

@Injectable()
export class AgentClient {
  private readonly logger = new Logger(AgentClient.name);
  private readonly http: AxiosInstance;

  constructor(private readonly config: ConfigService) {
    const baseURL = this.config.get<string>('AGENT_SERVICE_URL', 'http://agent:8001');
    // Research runs fan out across several web searches; the default
    // axios timeout would cut a legitimate run short.
    const timeout = Number(this.config.get<string>('AGENT_TIMEOUT_MS', '300000'));
    this.http = axios.create({ baseURL, timeout });
    this.logger.log(`Agent service base URL: ${baseURL}`);
  }

  private fail(context: string, error: unknown): never {
    const err = error as any;
    const status = err?.response?.status ?? 502;
    const detail = err?.response?.data?.detail ?? err?.message ?? 'unknown error';
    this.logger.error(`${context} failed: ${JSON.stringify(detail)}`);
    throw new HttpException(
      { message: `Agent service ${context} failed`, detail },
      status === 422 ? 422 : 502,
    );
  }

  async health(): Promise<Record<string, any>> {
    try {
      const { data } = await this.http.get('/health');
      return data;
    } catch (error) {
      this.fail('health check', error);
    }
  }

  async config_(): Promise<Record<string, any>> {
    try {
      const { data } = await this.http.get('/config');
      return data;
    } catch (error) {
      this.fail('config', error);
    }
  }

  async research(payload: {
    query: string;
    company?: AgentCompanyProfile | null;
    top_k?: number;
  }): Promise<AgentResearchResponse> {
    try {
      const { data } = await this.http.post<AgentResearchResponse>('/research', payload);
      return data;
    } catch (error) {
      this.fail('research', error);
    }
  }

  async corpus(): Promise<Record<string, any>> {
    try {
      const { data } = await this.http.get('/corpus');
      return data;
    } catch (error) {
      this.fail('corpus listing', error);
    }
  }

  async benchmarkCases(): Promise<Record<string, any>> {
    try {
      const { data } = await this.http.get('/evaluation/benchmark');
      return data;
    } catch (error) {
      this.fail('benchmark listing', error);
    }
  }

  async runEvaluation(payload: { label?: string; case_ids?: string[] }): Promise<Record<string, any>> {
    try {
      const { data } = await this.http.post('/evaluation/run', {
        label: payload.label ?? 'benchmark',
        case_ids: payload.case_ids ?? null,
        run_async: false,
      });
      return data;
    } catch (error) {
      this.fail('evaluation run', error);
    }
  }
}
