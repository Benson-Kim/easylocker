import type { Clock } from "./system";

/** What a device knows of the time. Neither of the two is right on its own. */
export interface DeviceTime {
  /** What the device shows. It may be wrong, and somebody may change it at any moment. */
  shown: () => number;
  /** Milliseconds that nobody can change. Many phones stop counting them while they sleep. */
  steady: () => number;
}

interface Reading {
  shown: number;
  steady: number;
}

export interface ServerClock extends Clock {
  asking: NonNullable<Clock["asking"]>;
  subscribe: NonNullable<Clock["subscribe"]>;
  /** The page itself was an answer too, and the first one. `askedAt` is on the steady count. */
  startFrom: (at: number, askedAt: number) => void;
}

const SECOND = 1_000;

/** What the server said the time was, with everything that passed since the question for it. */
interface Told {
  at: number;
  asked: Reading;
}

/**
 * The server's time, kept up between its answers. Every age on a page is measured with this one, so
 * a device that shows the wrong day calls nothing old that is fresh, and nothing fresh that is old.
 *
 * The time an answer took counts as passed, as caches do it (RFC 9111, 4.2.3), so an age may be a
 * moment too long and is never too short. An answer moves the clock only when it proves it wrong.
 */
export function createServerClock(device: DeviceTime): ServerClock {
  const listeners = new Set<() => void>();
  let known: Told | null = null;
  const read = (): Reading => ({ shown: device.shown(), steady: device.steady() });
  /** While a phone sleeps only the time it shows goes on. When that is set back, only the other. */
  const since = (then: Reading) => {
    const { shown, steady } = read();
    return Math.max(shown - then.shown, steady - then.steady);
  };
  const now = () => (known ? known.at + since(known.asked) : device.shown());

  const hear = (told: number, asked: Reading) => {
    const latest = told + SECOND + since(asked);
    const kept = now();
    if (known && kept >= told && kept <= latest) return;
    known = { at: latest, asked: read() };
    listeners.forEach((listener) => listener());
  };

  return Object.assign(now, {
    asking: () => {
      const asked = read();
      return (answer: Headers) => {
        const told = Date.parse(answer.get("Date") ?? "");
        if (!Number.isNaN(told)) hear(told, asked);
      };
    },
    startFrom: (at: number, askedAt: number) => {
      const { shown, steady } = read();
      hear(at, { shown: shown - (steady - askedAt), steady: askedAt });
    },
    subscribe: (onSet: () => void) => {
      listeners.add(onSet);
      return () => {
        listeners.delete(onSet);
      };
    },
  });
}
