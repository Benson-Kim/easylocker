"use client";

import { useCallback, useEffect, useState } from "react";

import type { LoadFailure } from "../../lib/api/failure";
import { useLoad } from "../../lib/useLoad";
import type { BookingPort, Quote, QuoteRequest } from "./port";

const WAIT_MS = 600;
const LONGEST_TIMER_MS = 2 ** 31 - 1;

export type QuoteState =
  | { kind: "needsDetails" }
  | { kind: "offline" }
  | { kind: "loading" }
  | { kind: "ready"; quote: Quote }
  | { kind: "failed"; failure: LoadFailure };

export interface QuoteOptions {
  ask: BookingPort["quote"];
  request: QuoteRequest | null;
  online: boolean;
}

/** The price for what the form says now. It waits for a pause in typing, and asks again on expiry. */
export function useQuote({ ask, request, online }: QuoteOptions) {
  const wanted = request && online ? JSON.stringify(request) : null;
  const [asked, setAsked] = useState(wanted);
  useEffect(() => {
    if (wanted === asked) return;
    const timer = setTimeout(() => setAsked(wanted), wanted === null ? 0 : WAIT_MS);
    return () => clearTimeout(timer);
  }, [wanted, asked]);

  const load = useCallback(
    (signal: AbortSignal) =>
      asked === null ? Promise.resolve(null) : ask(JSON.parse(asked) as QuoteRequest, signal),
    [ask, asked],
  );
  const { state, isLoading, reload } = useLoad(load);

  const quote = state.kind === "ready" ? state.value : null;
  useEffect(() => {
    if (!quote || quote.options.length === 0) return;
    const endsAt = Math.min(...quote.options.map(({ expiresAt }) => expiresAt));
    // Both times are the server's. By a phone whose clock is ahead every price would be over.
    const wait = Math.min(Math.max(endsAt - quote.asOf, 5_000), LONGEST_TIMER_MS);
    const timer = setTimeout(reload, wait);
    return () => clearTimeout(timer);
  }, [quote, reload]);

  const current = ((): QuoteState => {
    if (!request) return { kind: "needsDetails" };
    if (!online) return { kind: "offline" };
    if (wanted !== asked || state.kind === "loading") return { kind: "loading" };
    if (state.kind === "failed") return { kind: "failed", failure: state.failure };
    return state.value ? { kind: "ready", quote: state.value } : { kind: "loading" };
  })();
  return { state: current, isLoading, reload };
}
