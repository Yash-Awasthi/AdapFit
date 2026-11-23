/**
 * The typed half of the API client (plan m2.2.3).
 *
 * `types.gen.ts` says what every operation returns. This module turns that map into
 * the type a call site sees, and builds the path from the operation's own template,
 * so a screen cannot call a different endpoint than the one its type came from.
 */
import type { ApiOperation, ResponseName } from './types.gen';
import type {
  CommentResponse,
  FitnessChallengeResponse,
  GoalResponse,
  HydrateLogResponse,
  MeasurementResponse,
  MoodLogResponse,
  OneRepMaxEstimate,
  PhotoResponse,
  ShareResponse,
  UserProfileResponse,
  Verdict,
  WorkoutGenerateResponse,
} from './types.gen';
import { deleteJson, getJson, patchJson, postJson, putJson } from '../services/http';

/**
 * Model name -> declaration, for the models the migrated screens use.
 *
 * `types.gen.ts` maps operation -> model NAME but emits no name -> declaration map,
 * so this list is the missing link and is extended when a screen adopts a new model.
 * An operation outside it resolves to `unknown`, which a screen cannot read a field
 * off: safe, and a compile error at the call site rather than a silent `any`.
 */
interface ResponseModels {
  CommentResponse: CommentResponse;
  FitnessChallengeResponse: FitnessChallengeResponse;
  GoalResponse: GoalResponse;
  HydrateLogResponse: HydrateLogResponse;
  MeasurementResponse: MeasurementResponse;
  MoodLogResponse: MoodLogResponse;
  OneRepMaxEstimate: OneRepMaxEstimate;
  PhotoResponse: PhotoResponse;
  ShareResponse: ShareResponse;
  UserProfileResponse: UserProfileResponse;
  Verdict: Verdict;
  WorkoutGenerateResponse: WorkoutGenerateResponse;
}

type Body<N> = N extends keyof ResponseModels ? ResponseModels[N] : unknown;

/** The model an operation returns; `unknown` when this module has no declaration for it. */
export type ResponseOf<K extends ApiOperation> = ResponseName<K> extends `list[${infer Item}]`
  ? Body<Item>[]
  : Body<ResponseName<K>>;

type Scalar = string | number | boolean;

/** Template -> concrete path relative to API_V1, e.g. `/goals/7/update?user_id=u1`. */
export function operationPath<K extends ApiOperation>(
  operation: K,
  params: Record<string, Scalar> = {},
  query: Record<string, Scalar | undefined | null> = {},
): string {
  const template = operation.slice(operation.indexOf(' ') + 1);
  const path = template.replace(/\{([^}]+)\}/g, (hole) => {
    const name = hole.slice(1, -1);
    const value = params[name];
    if (value === undefined || value === null) throw new Error(`missing path parameter: ${name}`);
    return String(value);
  });
  const search = Object.entries(query)
    .filter(([, value]) => value !== undefined && value !== null)
    .map(([key, value]) => `${key}=${String(value)}`)
    .join('&');
  return (search ? `${path}?${search}` : path).replace(/^\/api\/v1/, '');
}

export const client = {
  get: <K extends ApiOperation>(
    operation: K,
    params?: Record<string, Scalar>,
    query?: Record<string, Scalar | undefined | null>,
  ) => getJson<ResponseOf<K>>(operationPath(operation, params, query)),
  post: <K extends ApiOperation>(
    operation: K,
    body?: unknown,
    params?: Record<string, Scalar>,
    query?: Record<string, Scalar | undefined | null>,
  ) => postJson<ResponseOf<K>>(operationPath(operation, params, query), body),
  patch: <K extends ApiOperation>(
    operation: K,
    body?: unknown,
    params?: Record<string, Scalar>,
    query?: Record<string, Scalar | undefined | null>,
  ) => patchJson<ResponseOf<K>>(operationPath(operation, params, query), body),
  put: <K extends ApiOperation>(
    operation: K,
    body?: unknown,
    params?: Record<string, Scalar>,
    query?: Record<string, Scalar | undefined | null>,
  ) => putJson<ResponseOf<K>>(operationPath(operation, params, query), body),
  del: <K extends ApiOperation>(
    operation: K,
    params?: Record<string, Scalar>,
    query?: Record<string, Scalar | undefined | null>,
  ) => deleteJson<ResponseOf<K>>(operationPath(operation, params, query)),
};
