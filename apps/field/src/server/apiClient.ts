import { type Answers, type ApiProblem, parseProblem, type Questions } from "@easylocker/contracts";

import type { Timer } from "../offline/ports";

/** A method and a path that the contract has. A wrong one does not compile. */
export type Address = keyof Answers;

type PartsOf<Path extends string> = Path extends `${string}{${infer Name}}${infer Rest}`
  ? Name | PartsOf<Rest>
  : never;

/** A question as the bytes that are sent, because a device signs exactly those. */
export interface Asked<At extends Address> {
  readonly address: At;
  readonly body?: Uint8Array;
}

export type ApiResult<Body = unknown> =
  | { readonly state: "OK"; readonly body: Body; readonly atMs: number | null }
  | { readonly state: "PROBLEM"; readonly problem: ApiProblem; readonly retryAfterMs: number }
  /** No answer. For a write, nobody knows whether it was done. */
  | { readonly state: "NO_ANSWER" };

export interface ApiClientOptions {
  readonly address: string;
  readonly fetch: typeof globalThis.fetch;
  readonly timer: Timer;
  readonly token: () => Promise<string | null>;
}

interface Around {
  readonly idempotencyKey?: string;
  readonly headers?: Readonly<Record<string, string>>;
  /** For the first question after a sign-in, before the token has an owner. */
  readonly token?: string;
  /** Requests that a device signs carry no session. */
  readonly isAnonymous?: boolean;
}

export type ApiRequest<At extends Address> = Asked<At> &
  Around & {
    readonly query?: Readonly<Record<string, string | number>>;
  } & ([PartsOf<At>] extends [never]
    ? { readonly parts?: never }
    : { readonly parts: Readonly<Record<PartsOf<At>, string>> });

/** An address that the contract does not have yet. Once it has it, this no longer compiles. */
type NotYet<At extends string> = At extends Address ? never : At;

const PATIENCE_MS = 20_000;

const bytesOf = (value: object) => new TextEncoder().encode(JSON.stringify(value));

export const question = <At extends Address & keyof Questions>(
  address: At,
  value: Questions[At] & object,
): Required<Asked<At>> => ({ address, body: bytesOf(value) });

/** One request, one answer, one time limit. It never tries again; the person does. */
export class ApiClient {
  constructor(private readonly options: ApiClientOptions) {}

  /**
   * The answer has the types of the contract. A server of another release may still send a word
   * that the contract does not have, so words are looked up with `meaningOf` and never assumed.
   */
  send<At extends Address>(request: ApiRequest<At>): Promise<ApiResult<Answers[At]>> {
    const { address, query = {}, parts = {}, body } = request;
    const filled = Object.entries<string>(parts).reduce<string>(
      (path, [name, value]) => path.replace(`{${name}}`, encodeURIComponent(value)),
      address,
    );
    const search = new URLSearchParams(
      Object.entries(query).map(([name, value]): [string, string] => [name, String(value)]),
    ).toString();
    const at = search === "" ? filled : `${filled}?${search}`;
    return this.exchange(at, body, request) as Promise<ApiResult<Answers[At]>>;
  }

  sendAhead<At extends string>(
    address: NotYet<At>,
    value: object,
    around: (body: Uint8Array) => Promise<Around>,
  ): Promise<ApiResult> {
    const body = bytesOf(value);
    return around(body).then((it) => this.exchange(address, body, it));
  }

  private async exchange(
    at: string,
    body: Uint8Array | undefined,
    around: Around,
  ): Promise<ApiResult> {
    const { address, fetch, timer, token } = this.options;
    const [method = "", path = ""] = at.split(" ");
    const stop = new AbortController();
    const patience = new AbortController();
    void timer.wait(PATIENCE_MS, patience.signal).then(() => {
      if (!patience.signal.aborted) stop.abort();
    });
    const gaveUp = new Promise<ApiResult>((resolve) => {
      stop.signal.addEventListener("abort", () => resolve({ state: "NO_ANSWER" }));
    });
    try {
      const { idempotencyKey, headers } = around;
      const session = around.isAnonymous ? null : (around.token ?? (await token()));
      const answer = fetch(`${address}${path}`, {
        method,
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

/** The server's router says so in its own words. A parcel that is not there says something else. */
export function isNoSuchAddress({ status, message }: ApiProblem): boolean {
  return (status === 404 && message === "Not Found") || status === 405;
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
