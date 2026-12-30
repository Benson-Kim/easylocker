import type { Clock, Timer } from "../ports";

export const systemClock: Clock = { nowMs: () => Date.now() };

export const systemTimer: Timer = {
  wait: (durationMs, signal) =>
    new Promise((resolve) => {
      if (signal?.aborted) return resolve();
      const finish = () => {
        clearTimeout(handle);
        signal?.removeEventListener("abort", finish);
        resolve();
      };
      const handle = setTimeout(finish, durationMs);
      signal?.addEventListener("abort", finish);
    }),
};
