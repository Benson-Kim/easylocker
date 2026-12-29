"use client";

import { useEffect, useRef, useState } from "react";

import { useClock } from "../../lib/clock/ClockProvider";
import { heldFor, noteTyped, takeHeld } from "../../lib/kept/typed";
import { useStaff } from "./StaffContext";

/**
 * State that comes back when the person had to sign in again in the middle of it. The step names
 * the record too. Not for ticks and second typings: those are asked for anew.
 */
export function useKept<Value>(step: string, initial: Value) {
  const { personId } = useStaff();
  const clock = useClock();
  const start = useRef(JSON.stringify(initial));
  const [value, setValue] = useState<Value>(
    () => (heldFor(personId, clock())?.steps[step] as Value | undefined) ?? initial,
  );
  useEffect(() => takeHeld(personId, step, clock()), [personId, step, clock]);
  useEffect(() => {
    noteTyped(personId, step, JSON.stringify(value) === start.current ? undefined : value);
  }, [personId, step, value]);
  return [value, setValue] as const;
}
