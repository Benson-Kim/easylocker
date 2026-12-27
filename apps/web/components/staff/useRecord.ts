"use client";

import { useEffect, useRef } from "react";

import { useLoad } from "../../lib/useLoad";

export interface RecordOptions<Value> {
  load: (signal: AbortSignal) => Promise<Value>;
  online: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
}

/** One record, read again as soon as the network is back. */
export function useRecord<Value extends { asOf: number }>(options: RecordOptions<Value>) {
  const { load, online, onLoaded } = options;
  const { state, isLoading, reload } = useLoad(load);
  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);
  const asOf = state.kind === "ready" ? state.value.asOf : null;
  useEffect(() => {
    if (asOf !== null) onLoaded?.(asOf);
  }, [asOf, onLoaded]);
  return { state, isLoading, reload, online };
}

export type RecordState<Value> = Omit<ReturnType<typeof useRecord>, "state"> & {
  state: ReturnType<typeof useLoad<Value>>["state"];
};
