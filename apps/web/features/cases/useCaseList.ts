"use client";

import { useMemo } from "react";

import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import { caseRow } from "./model";
import type { CasesPort } from "./port";

export interface CaseListOptions {
  port: CasesPort;
  online: boolean;
  reportHref: string;
}

export function useCaseList({ port, online, reportHref }: CaseListOptions) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const list = usePaged({ load: port.list, online });
  const { state } = list;
  const rows = useMemo(
    () =>
      state.kind === "ready"
        ? state.value.cases.map((one) => caseRow(one, now, messages, format))
        : [],
    [state, now, messages, format],
  );
  return { list, rows, reportHref };
}

export type CaseListWorkflow = ReturnType<typeof useCaseList>;
