"use client";

import { type MouseEvent, type ReactNode, useState } from "react";

import { useClock } from "../lib/clock/ClockProvider";

const SETTLE_MS = 1_000;

export interface FreshActionsProps {
  className?: string | undefined;
  children: ReactNode;
}

/**
 * Actions that appear where another button was just pressed. The second press of a double press
 * was meant for that button, so it does nothing here.
 */
export function FreshActions({ className, children }: FreshActionsProps) {
  const clock = useClock();
  const [shownAt] = useState(clock);
  const ignoreEarly = (event: MouseEvent) => {
    const age = clock() - shownAt;
    if (age < 0 || age >= SETTLE_MS) return;
    event.preventDefault();
    event.stopPropagation();
  };
  return (
    <div className={className} onClickCapture={ignoreEarly}>
      {children}
    </div>
  );
}
