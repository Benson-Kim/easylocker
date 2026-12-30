"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { entryRow, isFinished, writeTrouble } from "./model";
import type { CasesPort, Photo } from "./port";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;

export interface CaseOptions {
  port: CasesPort;
  caseId: string;
  online: boolean;
  startsWith?: string;
}

export function useCase({ port, caseId, online, startsWith = "" }: CaseOptions) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const load = useCallback((signal: AbortSignal) => port.read(caseId, signal), [port, caseId]);
  const { state, isLoading, reload } = useLoad(load);
  const details = state.kind === "ready" ? state.value : null;

  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);

  const [message, setMessage] = useState(startsWith);
  const [photos, setPhotos] = useState<readonly Photo[]>([]);
  const [isEmpty, setIsEmpty] = useState(false);
  const clear = () => {
    setMessage("");
    setPhotos([]);
    setIsEmpty(false);
  };
  const [isAdded, setIsAdded] = useState(false);
  const add = useMutation(port.add, () => {
    clear();
    setIsAdded(true);
    reload();
  });
  const trouble = writeTrouble(add.state);
  const isChanged = trouble?.kind === "changed";
  useEffect(() => {
    if (isChanged) reload();
  }, [isChanged, reload]);

  const entries = useMemo(
    () => details?.entries.map((entry) => entryRow(entry, now, messages, format)) ?? [],
    [details, now, messages, format],
  );
  return {
    state,
    reload,
    online,
    staleAfter: online ? STALE_AFTER : undefined,
    entries,
    isFinished: details !== null && isFinished(details),
    form: {
      message,
      photos,
      isEmpty,
      trouble,
      isChanged,
      isAdded,
      // Until the newest entries are on screen nobody can say they have been read.
      isBusy: add.state.kind === "running" || (isChanged && isLoading),
      write: (next: string) => {
        setMessage(next);
        setIsEmpty(false);
        setIsAdded(false);
      },
      setPhotos,
      discard: () => {
        clear();
        add.reset();
      },
      send: () => {
        if (!details) return;
        const text = message.trim();
        if (text === "" && photos.length === 0) return setIsEmpty(true);
        void add.run({ caseId, version: details.version, message: text, photos });
      },
    },
  };
}

export type CaseWorkflow = ReturnType<typeof useCase>;
