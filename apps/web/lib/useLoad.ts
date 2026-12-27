"use client";

import { useCallback, useEffect, useState } from "react";

import { describeFailure, type FailureKind, type LoadFailure } from "./api/failure";
import { useClock } from "./clock/ClockProvider";

export type LoadState<Value> =
  | { kind: "loading" }
  | {
      kind: "ready";
      value: Value;
      /** The last try to refresh brought nothing newer, so the value is as old as it says. */
      isRefreshFailed?: boolean;
    }
  | { kind: "failed"; failure: LoadFailure };

type Load<Value> = (signal: AbortSignal) => Promise<Value>;

/** Answers after which this person may not see the value any more. No other failure is about it. */
const TAKES_AWAY: readonly FailureKind[] = ["signedOut", "noPermission", "notFound"];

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
          return before?.kind === "ready" && !TAKES_AWAY.includes(failure.kind)
            ? { ...before, isRefreshFailed: true }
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
