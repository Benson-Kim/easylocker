import { TransportError } from "../errors";
import type { SyncTransport } from "../ports";
import { SIGNATURE_HEADER } from "../wire/deviceRequest";

export interface HttpSyncOptions {
  readonly url: string;
  /** Signs the bytes that are sent. Null when this phone has lost its key. */
  readonly sign: (body: Uint8Array) => Promise<string | null>;
  readonly fetch: typeof globalThis.fetch;
}

const BUSY = new Set([429, 503]);
const MAY_SUCCEED_LATER = new Set([408, 425]);
const LONGEST_WAIT_MS = 15 * 60_000;
const ON_THIS_COMPUTER = /^http:\/\/localhost(:\d+)?\//;

function serverTimeOf(response: Response): number | null {
  const time = Date.parse(response.headers.get("date") ?? "");
  return Number.isNaN(time) ? null : time;
}

function retryAfterOf(response: Response): number {
  const seconds = Number(response.headers.get("retry-after"));
  return Number.isFinite(seconds) && seconds > 0 ? Math.min(seconds * 1_000, LONGEST_WAIT_MS) : 0;
}

/** `server/address.ts` keeps `localhost` out of every release build. */
export function httpSyncTransport(options: HttpSyncOptions): SyncTransport {
  if (!options.url.startsWith("https://") && !ON_THIS_COMPUTER.test(options.url)) {
    throw new Error("events are only sent over HTTPS");
  }
  return {
    async exchange(batch, signal) {
      try {
        const body = new TextEncoder().encode(JSON.stringify(batch));
        const signature = await options.sign(body);
        if (signature === null) throw new TransportError("REFUSED");
        const response = await options.fetch(options.url, {
          method: "POST",
          redirect: "error",
          headers: { "Content-Type": "application/json", [SIGNATURE_HEADER]: signature },
          body,
          signal,
        });
        if (BUSY.has(response.status)) throw new TransportError("BUSY", retryAfterOf(response));
        if (response.ok) {
          return { body: (await response.json()) as unknown, serverTimeMs: serverTimeOf(response) };
        }
        const isFinal = response.status < 500 && !MAY_SUCCEED_LATER.has(response.status);
        throw new TransportError(isFinal ? "REFUSED" : "NO_ANSWER");
      } catch (error) {
        throw error instanceof TransportError ? error : new TransportError("NO_ANSWER");
      }
    },
  };
}
