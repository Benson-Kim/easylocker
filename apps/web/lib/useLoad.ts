"use client";

import { useCallback, useEffect, useState } from "react";

import { describeFailure, type LoadFailure } from "./apiFailure";
import { useClock } from "./clock/ClockProvider";

export type LoadState<Value> =
  { kind: "loading" } | { kind: "ready"; value: Value } | { kind: "failed"; failure: LoadFailure };

/** Loads on mount and on reload, and drops an answer that a newer request has replaced. */
export function useLoad<Value>(load: (signal: AbortSignal) => Promise<Value>) {
  const clock = useClock();
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<LoadState<Value>>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    const settle = (next: LoadState<Value>) => {
      if (!controller.signal.aborted) setState(next);
    };
    load(controller.signal).then(
      (value) => settle({ kind: "ready", value }),
      (error: unknown) => settle({ kind: "failed", failure: describeFailure(error, clock()) }),
    );
    return () => controller.abort();
  }, [load, clock, attempt]);

  const reload = useCallback(() => {
    setState((current) => (current.kind === "failed" ? { kind: "loading" } : current));
    setAttempt((count) => count + 1);
  }, []);
  return { state, reload };
}
