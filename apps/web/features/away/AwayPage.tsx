"use client";

import { useEffect } from "react";

/** Never with a version in it. A worker is replaced, and removed, only under its own address. */
const WORKER_PATH = "/worker.js";

async function settle(isWanted: boolean): Promise<void> {
  const { serviceWorker } = navigator;
  if (isWanted) {
    await serviceWorker.register(WORKER_PATH, { updateViaCache: "none" });
    return;
  }
  const known = await serviceWorker.getRegistrations();
  await Promise.all(known.map((one) => one.unregister()));
}

/** Keeps our own page on this device, for when the next one cannot be reached, or takes it off. */
export function AwayPage({ isWanted }: { isWanted: boolean }) {
  useEffect(() => {
    if (process.env.NODE_ENV === "development" || !("serviceWorker" in navigator)) return;
    // Without it the browser shows its own page, as before, so there is nothing to tell anybody.
    settle(isWanted).catch(() => undefined);
  }, [isWanted]);
  return null;
}
