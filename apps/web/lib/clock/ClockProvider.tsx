"use client";

import { createContext, type ReactNode, useContext, useEffect, useState } from "react";

/** Milliseconds since the epoch. Reading it never happens outside this module. */
export type Clock = () => number;

export const systemClock: Clock = () => Date.now();

const ClockContext = createContext<Clock>(systemClock);

export function ClockProvider({ clock, children }: { clock: Clock; children: ReactNode }) {
  return <ClockContext value={clock}>{children}</ClockContext>;
}

export function useClock(): Clock {
  return useContext(ClockContext);
}

const TICK_MS = 30_000;

/** The current time, refreshed often enough for ages shown in minutes. */
export function useNow(): number {
  const clock = useClock();
  const [now, setNow] = useState(clock);
  useEffect(() => {
    const timer = setInterval(() => setNow(clock()), TICK_MS);
    return () => clearInterval(timer);
  }, [clock]);
  return now;
}
