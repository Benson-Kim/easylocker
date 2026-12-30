"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useClock } from "../clock/ClockProvider";
import { ApiFailure } from "./failure";
import { type Intent, intentAfter, intentFor, newIdempotencyKey } from "./intent";
import { ORGANISATION_CHANGED, type Problem, unreachable } from "./problem";

export interface MutationFailure {
  problem: Problem;
  at: number;
  /** False when nobody can say yet whether it happened. Sending again is then the way to know. */
  isRefusal: boolean;
}

export type MutationState =
  { kind: "idle" } | { kind: "running" } | { kind: "failed"; failure: MutationFailure };

const idle: MutationState = { kind: "idle" };

/** One write at a time, with one idempotency key for each thing asked for. */
export function useMutation<Input, Answer>(
  write: (input: Input, key: string) => Promise<Answer>,
  onDone: (answer: Answer, input: Input) => void,
) {
  const clock = useClock();
  const [state, setState] = useState<MutationState>(idle);
  const intent = useRef<Intent | null>(null);
  const running = useRef(false);
  const last = useRef<{ input: Input } | null>(null);
  /** The try whose answer never came, while its key is in use. */
  const unanswered = useRef<{ key: string; failure: MutationFailure } | null>(null);
  const mounted = useRef(true);
  const done = useRef(onDone);
  useEffect(() => {
    done.current = onDone;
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
      last.current = { input };
      const current = intentFor(intent.current, input, newIdempotencyKey);
      intent.current = current;
      setState({ kind: "running" });
      try {
        const answer = await write(input, current.key);
        intent.current = null;
        if (!mounted.current) return;
        setState(idle);
        done.current(answer, input);
      } catch (error) {
        intent.current = intentAfter(current, error);
        let failure: MutationFailure =
          error instanceof ApiFailure
            ? { problem: error.problem, at: error.at, isRefusal: error.isRefusal }
            : { problem: unreachable(), at: clock(), isRefusal: false };
        if (!failure.isRefusal) unanswered.current = { key: current.key, failure };
        else if (
          failure.problem.code === ORGANISATION_CHANGED &&
          unanswered.current?.key === current.key
        ) {
          failure = unanswered.current.failure;
        }
        if (mounted.current) setState({ kind: "failed", failure });
      } finally {
        running.current = false;
      }
    },
    [write, clock],
  );
  const reset = useCallback(() => setState(idle), []);
  /** Asks for the very same thing, whatever the page has read since. */
  const again = useCallback(async () => {
    if (last.current) await run(last.current.input);
  }, [run]);
  return { state, run, again, reset };
}
