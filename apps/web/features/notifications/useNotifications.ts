"use client";

import { useMemo, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import { markTrouble, notificationRow } from "./model";
import type { NotificationsPort } from "./port";

export interface NotificationsOptions {
  port: NotificationsPort;
  online: boolean;
}

export function useNotifications({ port, online }: NotificationsOptions) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const list = usePaged({ load: port.load, online });
  const { state, reload } = list;
  const [isMarked, setIsMarked] = useState(false);
  const mark = useMutation(port.markAllRead, () => {
    setIsMarked(true);
    reload();
  });
  const page = state.kind === "ready" ? state.value : null;
  const rows = useMemo(
    () => page?.notifications.map((one) => notificationRow(one, now, messages, format)) ?? [],
    [page, now, messages, format],
  );
  return {
    list,
    rows,
    online,
    unread: page?.unread ?? 0,
    trouble: markTrouble(mark.state),
    isMarked,
    isMarking: mark.state.kind === "running",
    markAllRead: () => {
      if (page) void mark.run({ until: page.asOf });
    },
  };
}

export type NotificationsWorkflow = ReturnType<typeof useNotifications>;
