"use client";

import { useCallback, useMemo, useState } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import { returnRow } from "./model";
import type { ReturnsPort, ReturnView } from "./port";

export interface ReturnsOptions {
  port: ReturnsPort;
  online: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
}

export function useReturns({ port, online, onLoaded }: ReturnsOptions) {
  const messages = useLanguage();
  const [view, setView] = useState<ReturnView>("coming");
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.load(view, cursor, signal),
    [port, view],
  );
  const list = usePaged({ load, online, onLoaded });
  const { state } = list;
  const rows = useMemo(
    () =>
      state.kind === "ready" ? state.value.parcels.map((one) => returnRow(one, messages)) : [],
    [state, messages],
  );
  return { list, rows, view, setView, online };
}

export type ReturnsWorkflow = ReturnType<typeof useReturns>;
