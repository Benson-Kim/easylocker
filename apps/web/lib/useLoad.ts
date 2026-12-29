"use client";

import { useCallback, useEffect, useState } from "react";

import { describeFailure, type LoadFailure, type Wait } from "./api/failure";
import { useClock } from "./clock/ClockProvider";

export type LoadState<Value> =
  | { kind: "loading" }
  | {
      kind: "ready";
      value: Value;
      /** The last try to refresh did not reach the server, so the value is as old as it says. */
      isRefreshFailed?: boolean;
      /** The last try came too soon after too many parcels. What is open stays open. */
      wait?: Wait | null;
    }
  | { kind: "failed"; failure: LoadFailure };

type Load<Value> = (signal: AbortSignal) => Promise<Value>;

/**
 * Loads on mount, on reload and when `load` changes. An answer that a newer request has replaced
 * is dropped, and a value never stays on screen for a question it does not answer.
 */
export function useLoad<Value>(load: Load<Value>) {
  const clock = useClock();
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<{
    load: Load<Value>;
    attempt: number;
    state: LoadState<Value>;
  } | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    const settle = (next: (before: LoadState<Value> | null) => LoadState<Value>) => {
      if (controller.signal.aborted) return;
      setSettled((before) => ({
        load,
        attempt,
        state: next(before && before.load === load ? before.state : null),
      }));
    };
    load(controller.signal).then(
      (value) => settle(() => ({ kind: "ready", value })),
      (error: unknown) =>
        settle((before) => {
          const failure = describeFailure(error, clock());
          const isKept = failure.kind === "unreachable" || failure.wait?.isAboutParcels;
          return before?.kind === "ready" && isKept
            ? { ...before, isRefreshFailed: true, wait: failure.wait }
            : { kind: "failed", failure };
        }),
    );
    return () => controller.abort();
  }, [load, clock, attempt]);

  const reload = useCallback(() => {
    setSettled((before) => (before?.state.kind === "failed" ? null : before));
    setAttempt((count) => count + 1);
  }, []);
  const state: LoadState<Value> =
    settled && settled.load === load ? settled.state : { kind: "loading" };
  /** True until the newest request is settled, also while an older answer is still shown. */
  const isLoading = settled?.load !== load || settled.attempt !== attempt;
  return { state, isLoading, reload };
}
