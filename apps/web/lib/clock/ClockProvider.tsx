"use client";

import { createContext, type ReactNode, useContext, useEffect, useState } from "react";

import { type Clock, systemClock } from "./system";

export { type Clock, systemClock };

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
