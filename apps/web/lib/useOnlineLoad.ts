"use client";

import { useEffect, useRef } from "react";

import { useLoad } from "./useLoad";

const STALE_AFTER = 15 * 60_000;

/** Loads as `useLoad` does, and once more when the network is back. */
export function useOnlineLoad<Value>(
  load: (signal: AbortSignal) => Promise<Value>,
  online: boolean,
) {
  const { state, isLoading, reload } = useLoad(load);
  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);
  return { state, isLoading, reload, staleAfter: online ? STALE_AFTER : undefined };
}
