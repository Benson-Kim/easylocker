"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useClock } from "../clock/ClockProvider";
import { ApiFailure } from "./failure";
import { type Intent, intentAfter, intentFor, newIdempotencyKey } from "./intent";
import { type Problem, unreachable } from "./problem";

export interface MutationFailure {
  problem: Problem;
  at: number;
  /** False when nobody can say yet whether it happened. Sending again is then the way to know. */
  isRefusal: boolean;
}

export type MutationState =
  { kind: "idle" } | { kind: "running" } | { kind: "failed"; failure: MutationFailure };

const idle: MutationState = { kind: "idle" };

export interface Unsettled<Input> {
  intent: Intent;
  input: Input;
}

export interface MutationOptions<Input> {
  /** One that was sent before this page was opened, and whose answer never came. */
  resumed?: Unsettled<Input> | null;
  /** What nobody knows the outcome of, from the moment it is sent. Null once it is known. */
  onUnsettled?: (unsettled: Unsettled<Input> | null) => void;
}

/** One write at a time, with one idempotency key for each thing asked for. */
export function useMutation<Input, Answer>(
  write: (input: Input, key: string) => Promise<Answer>,
  onDone: (answer: Answer, input: Input) => void,
  options: MutationOptions<Input> = {},
) {
  const clock = useClock();
  const { resumed = null } = options;
  const [state, setState] = useState<MutationState>(() =>
    resumed
      ? { kind: "failed", failure: { problem: unreachable(), at: clock(), isRefusal: false } }
      : idle,
  );
  const intent = useRef<Intent | null>(resumed?.intent ?? null);
  const running = useRef(false);
  const mounted = useRef(true);
  const done = useRef(onDone);
  const unsettled = useRef(options.onUnsettled);
  useEffect(() => {
    done.current = onDone;
    unsettled.current = options.onUnsettled;
  });
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const run = useCallback(
    async (input: Input) => {
      if (running.current) return;
      running.current = true;
      const current = intentFor(intent.current, input, newIdempotencyKey);
      intent.current = current;
      unsettled.current?.({ intent: current, input });
      setState({ kind: "running" });
      try {
        const answer = await write(input, current.key);
        intent.current = null;
        unsettled.current?.(null);
        if (!mounted.current) return;
        setState(idle);
        done.current(answer, input);
      } catch (error) {
        intent.current = intentAfter(current, error);
        if (!intent.current) unsettled.current?.(null);
        const failure =
          error instanceof ApiFailure
            ? { problem: error.problem, at: error.at, isRefusal: error.isRefusal }
            : { problem: unreachable(), at: clock(), isRefusal: false };
        if (mounted.current) setState({ kind: "failed", failure });
      } finally {
        running.current = false;
      }
    },
    [write, clock],
  );
  const reset = useCallback(() => setState(idle), []);
  return { state, run, reset };
}
