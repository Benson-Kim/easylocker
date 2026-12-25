"use client";

import { useMemo, useState } from "react";

import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { draftRows } from "./model";
import type { DraftsPort } from "./port";

export interface DraftsOptions {
  port: DraftsPort;
  online: boolean;
  /** False while the organisation may not book. Drafts stay, and can be edited or deleted. */
  canSend: boolean;
  startsAsking?: string | null;
}

export function useDrafts({ port, online, canSend, startsAsking = null }: DraftsOptions) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const { drafts, sending, elsewhere, askAgain, remove, isReadable } = port;
  const [asking, setAsking] = useState<string | null>(startsAsking);
  const [attempt, setAttempt] = useState(0);
  const rows = useMemo(
    () => draftRows(drafts, { sending, now }, messages, format),
    [drafts, sending, now, messages, format],
  );
  const canRead = useMemo(() => attempt >= 0 && isReadable(), [attempt, isReadable]);
  const refused = rows.filter(({ status }) => status === "REFUSED").length;
  return {
    rows,
    refused,
    lastDay: rows.filter(({ isLastDay }) => isLastDay).length,
    online,
    canSend,
    elsewhere,
    canRead,
    readAgain: () => setAttempt((count) => count + 1),
    askAgain: () => void askAgain(),
    removal: {
      row: rows.find(({ key }) => key === asking) ?? null,
      ask: setAsking,
      close: () => setAsking(null),
      confirm: () => {
        if (asking) remove(asking);
        setAsking(null);
      },
    },
  };
}

export type DraftsWorkflow = ReturnType<typeof useDrafts>;
