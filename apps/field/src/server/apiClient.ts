import { type ApiProblem, parseProblem } from "@easylocker/contracts";

import type { Timer } from "../offline/ports";

export type ApiResult =
  | { readonly state: "OK"; readonly body: unknown; readonly atMs: number | null }
  | { readonly state: "PROBLEM"; readonly problem: ApiProblem; readonly retryAfterMs: number }
  /** No answer. For a write, nobody knows whether it was done. */
  | { readonly state: "NO_ANSWER" };

export interface ApiClientOptions {
  readonly address: string;
  readonly fetch: typeof globalThis.fetch;
  readonly timer: Timer;
  readonly token: () => Promise<string | null>;
}

export interface ApiRequest {
  readonly method: "GET" | "POST" | "PUT";
  readonly path: string;
  readonly body?: Uint8Array;
  readonly idempotencyKey?: string;
  readonly headers?: Readonly<Record<string, string>>;
  /** For the first question after a sign-in, before the token has an owner. */
  readonly token?: string;
  /** Requests that a device signs carry no session. */
  readonly isAnonymous?: boolean;
}

const PATIENCE_MS = 20_000;

export const bytesOf = (value: object) => new TextEncoder().encode(JSON.stringify(value));

/** One request, one answer, one time limit. It never tries again; the person does. */
export class ApiClient {
  constructor(private readonly options: ApiClientOptions) {}

  async send(request: ApiRequest): Promise<ApiResult> {
    const { address, fetch, timer, token } = this.options;
    const stop = new AbortController();
    const patience = new AbortController();
    void timer.wait(PATIENCE_MS, patience.signal).then(() => {
      if (!patience.signal.aborted) stop.abort();
    });
    const gaveUp = new Promise<ApiResult>((resolve) => {
      stop.signal.addEventListener("abort", () => resolve({ state: "NO_ANSWER" }));
    });
    try {
      const session = request.isAnonymous ? null : (request.token ?? (await token()));
      const { body, idempotencyKey, headers } = request;
      const answer = fetch(`${address}${request.path}`, {
        method: request.method,
        redirect: "error",
        signal: stop.signal,
        headers: {
          Accept: "application/json",
          ...(session === null ? {} : { Authorization: `Bearer ${session}` }),
          ...(body === undefined ? {} : { "Content-Type": "application/json" }),
          ...(idempotencyKey === undefined ? {} : { "Idempotency-Key": idempotencyKey }),
          ...headers,
        },
        ...(body === undefined ? {} : { body: body as Uint8Array<ArrayBuffer> }),
      }).then(read);
      return await Promise.race([answer, gaveUp]);
    } catch {
      return { state: "NO_ANSWER" };
    } finally {
      patience.abort();
    }
  }
}

async function read(response: Response): Promise<ApiResult> {
  const bodyText = await response.text();
  if (response.ok) {
    const atMs = Date.parse(response.headers.get("date") ?? "");
    try {
      const body: unknown = bodyText === "" ? null : JSON.parse(bodyText);
      return { state: "OK", body, atMs: Number.isNaN(atMs) ? null : atMs };
    } catch {
      return { state: "NO_ANSWER" };
    }
  }
  const { status, headers } = response;
  const problem = parseProblem({ status, bodyText, requestId: headers.get("x-request-id") });
  const seconds = Number(headers.get("retry-after"));
  return { state: "PROBLEM", problem, retryAfterMs: seconds > 0 ? seconds * 1_000 : 0 };
}
