"use client";

import { createContext, type ReactNode, useContext, useEffect, useState } from "react";

import { createServerClock } from "./serverClock";
import { type Clock, systemClock } from "./system";

export { type Clock, systemClock };

const ClockContext = createContext<Clock>(systemClock);

export function ClockProvider({ clock, children }: { clock: Clock; children: ReactNode }) {
  return <ClockContext value={clock}>{children}</ClockContext>;
}

function clockFrom(drawnAt: number): Clock {
  const clock = createServerClock({ shown: systemClock, steady: () => performance.now() });
  if (typeof window === "undefined") return clock;
  const [page] = performance.getEntriesByType("navigation") as PerformanceNavigationTiming[];
  clock.startFrom(drawnAt, page?.requestStart ?? 0);
  return clock;
}

/** Gives everything below it the server's time. `drawnAt` is when the server drew this page. */
export function ServerClock({ drawnAt, children }: { drawnAt: number; children: ReactNode }) {
  const [clock] = useState(() => clockFrom(drawnAt));
  return <ClockProvider clock={clock}>{children}</ClockProvider>;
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
    const read = () => setNow(clock());
    const timer = setInterval(read, TICK_MS);
    const stop = clock.subscribe?.(read);
    return () => {
      clearInterval(timer);
      stop?.();
    };
  }, [clock]);
  return now;
}
