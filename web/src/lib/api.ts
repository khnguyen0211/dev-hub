// The one API client: openapi-fetch on the generated types (contracts/openapi.json → api/api-types.ts).
// Every request sends the session cookie and the CSRF header (tech design D5.1); errors become ApiError
// carrying the server's stable code, its cause and its fix (ADR 0014), so screens show the server's words instead of
// guessing.
import createClient, { type Middleware } from "openapi-fetch";
import type { paths } from "../api/api-types";

/** One reason of a refusal: the path, name or field it is about, its cause (`message`) and its fix. */
export type Problem = { path: string; code: string; message: string; fix?: string; where?: string };

export class ApiError extends Error {
  /** What is wrong and why; a server older than 0.3.0 sends only `message`, which then is the cause. */
  readonly cause: string;
  /** The next step; undefined from a server older than 0.3.0. */
  readonly fix: string | undefined;
  readonly problems: Problem[];

  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly details: Record<string, unknown> = {},
    cause?: string,
    fix?: string,
  ) {
    super(message);
    this.cause = cause ?? message;
    this.fix = fix;
    this.problems = Array.isArray(details.problems) ? (details.problems as Problem[]) : [];
  }

  /** The problem about one form field (its `path`, or `where` before 0.3.0), to show under that field. */
  problemAt(path: string): Problem | undefined {
    return this.problems.find((p) => p.path === path || p.where === path);
  }
}

const csrf: Middleware = {
  onRequest({ request }) {
    request.headers.set("X-DevHub-Request", "1");
    return request;
  },
};

export const api = createClient<paths>({ baseUrl: "", credentials: "same-origin" });
api.use(csrf);

type ErrorBody = {
  error?: { code?: string; message?: string; cause?: string; fix?: string; details?: Record<string, unknown> };
};

/** Unwrap an openapi-fetch result: the data, or an ApiError with the server's code, cause and fix. */
export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.response.ok) return result.data as T;
  const body = (result.error ?? {}) as ErrorBody;
  throw new ApiError(
    result.response.status,
    body.error?.code ?? "http_error",
    body.error?.message ?? `The server answered ${result.response.status}.`,
    body.error?.details ?? {},
    body.error?.cause,
    body.error?.fix,
  );
}

/** URL of a download endpoint (files are streamed by the browser, not through fetch). */
export function downloadUrl(path: string, query: Record<string, string | number | undefined> = {}): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) if (value !== undefined) params.set(key, String(value));
  const qs = params.toString();
  return qs ? `${path}?${qs}` : path;
}
