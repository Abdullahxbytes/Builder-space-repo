import type { MetaResponse, PlanRequest, PlanResponse, RecalculateRequest } from '../types/api';
import { calculateMockPlan, createMockSchedule, MOCK_META_RESPONSE } from '../mocks/planResponse';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
const USE_MOCK_API = import.meta.env.VITE_USE_MOCK_API !== 'false';

const requestTimeouts = { '/plan': 10_000, '/recalculate': 5_000, '/meta': 5_000 };
type Endpoint = keyof typeof requestTimeouts;
type ApiErrorCode = 'timeout' | 'network' | 'validation' | 'server' | 'http' | 'invalid_response';

interface ValidationIssue {
  field: string;
  message: string;
}

export class ApiError extends Error {
  constructor(
    readonly code: ApiErrorCode,
    message: string,
    readonly status?: number,
    readonly validationDetails: ValidationIssue[] = [],
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

function parseValidationDetails(payload: unknown): ValidationIssue[] {
  if (typeof payload !== 'object' || payload === null || !('detail' in payload)) return [];
  const { detail } = payload;
  if (typeof detail === 'string') return [{ field: '', message: detail }];
  if (!Array.isArray(detail)) return [];

  return detail.flatMap((issue: unknown) => {
    if (typeof issue !== 'object' || issue === null || !('msg' in issue) || typeof issue.msg !== 'string') return [];
    const location = 'loc' in issue && Array.isArray(issue.loc) ? issue.loc : [];
    const field = location.filter((part: unknown, index: number) =>
      (typeof part === 'string' || typeof part === 'number') && !(index === 0 && part === 'body'),
    ).join('.');
    return [{ field, message: issue.msg }];
  });
}

async function requestJson<T>(path: Endpoint, body?: PlanRequest | RecalculateRequest): Promise<T> {
  const url = `${API_BASE_URL.replace(/\/+$/, '')}${path}`;
  const controller = new AbortController();
  const timeoutMs = requestTimeouts[path];
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      signal: controller.signal,
      ...(body === undefined ? { method: 'GET' } : {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    });

    if (response.status === 422) {
      const payload: unknown = await response.json().catch((error: unknown) => {
        if (error instanceof SyntaxError) return undefined;
        throw error;
      });
      throw new ApiError('validation', `RationSmart ${path} rejected the request inputs.`, 422, parseValidationDetails(payload));
    }
    if (!response.ok) {
      const code = response.status >= 500 ? 'server' : 'http';
      throw new ApiError(code, `RationSmart ${path} returned HTTP ${response.status}.`, response.status);
    }

    try {
      return await response.json();
    } catch (error) {
      if (error instanceof SyntaxError) {
        throw new ApiError('invalid_response', `RationSmart ${path} returned invalid JSON.`, response.status);
      }
      throw error;
    }
  } catch (error) {
    if (controller.signal.aborted) {
      throw new ApiError('timeout', `RationSmart ${path} timed out after ${timeoutMs} ms.`);
    }
    if (error instanceof ApiError) throw error;
    throw new ApiError('network', `Could not reach RationSmart ${path}.`);
  } finally {
    clearTimeout(timeout);
  }
}

export async function fetchMeta(): Promise<MetaResponse> {
  if (USE_MOCK_API) {
    return structuredClone(MOCK_META_RESPONSE);
  }

  return requestJson<MetaResponse>('/meta');
}

export async function generatePlan(req: PlanRequest): Promise<PlanResponse> {
  if (USE_MOCK_API) {
    await new Promise<void>((resolve) => setTimeout(resolve, 400));

    return calculateMockPlan({
      budget_pkr: req.budget_pkr,
      days: req.days,
      headcount: req.headcount,
      meals_per_day: req.meals_per_day,
      zone_id: req.zone_id ?? 'G_SECTORS',
      excluded_sku_ids: req.excluded_sku_ids,
      schedule: createMockSchedule(req.days, req.meals_per_day),
    });
  }

  return requestJson<PlanResponse>('/plan', req);
}

export async function recalculatePlan(req: RecalculateRequest): Promise<PlanResponse> {
  if (USE_MOCK_API) {
    return calculateMockPlan(req);
  }

  return requestJson<PlanResponse>('/recalculate', req);
}
