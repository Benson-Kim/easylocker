"use client";

import { useCallback, useMemo, useState } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useKeptPlace } from "../../lib/listPlace";
import { usePaged } from "../../lib/usePaged";
import { returnRow } from "./model";
import { RETURN_VIEWS, type ReturnsPort, type ReturnView } from "./port";

export interface ReturnsOptions {
  port: ReturnsPort;
  online: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
}

export function useReturns({ port, online, onLoaded }: ReturnsOptions) {
  const messages = useLanguage();
  const kept = useKeptPlace();
  const [view, setView] = useState<ReturnView>(
    () => RETURN_VIEWS.find((one) => one === kept?.question) ?? "coming",
  );
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.load(view, cursor, signal),
    [port, view],
  );
  const list = usePaged({ load, online, onLoaded, kept, question: view });
  const { state } = list;
  const rows = useMemo(
    () =>
      state.kind === "ready" ? state.value.parcels.map((one) => returnRow(one, messages)) : [],
    [state, messages],
  );
  return { list, rows, view, setView, online };
}

export type ReturnsWorkflow = ReturnType<typeof useReturns>;
