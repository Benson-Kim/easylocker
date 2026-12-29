"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { describeFailure, type FailureKind, manyParcels, type Wait } from "../../lib/api/failure";

export type Asked<Value> =
  | { kind: "notAsked" }
  | { kind: "asking" }
  | { kind: "known"; value: Value }
  | { kind: "waiting"; wait: Wait }
  | { kind: "failed"; because: FailureKind };

/**
 * Something that is read only when somebody presses, never before and never again by itself,
 * because the server writes down who saw it.
 */
export function useAsked<Value>(read: (signal: AbortSignal) => Promise<Value>) {
  const [state, setState] = useState<Asked<Value>>({ kind: "notAsked" });
  const asked = useRef<AbortController | null>(null);
  useEffect(() => () => asked.current?.abort(), []);
  const ask = useCallback(async () => {
    const asking = new AbortController();
    asked.current = asking;
    setState({ kind: "asking" });
    try {
      const value = await read(asking.signal);
      if (!asking.signal.aborted) setState({ kind: "known", value });
    } catch (error) {
      if (asking.signal.aborted) return;
      const wait = manyParcels(error);
      setState(
        wait
          ? { kind: "waiting", wait }
          : { kind: "failed", because: describeFailure(error, 0).kind },
      );
    }
  }, [read]);
  return { state, ask };
}
