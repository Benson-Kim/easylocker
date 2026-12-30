"use client";

import { useCallback, useEffect, useMemo, useRef } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { organisationScreen } from "./model";
import type { OrganisationPort } from "./port";

const STALE_AFTER = 15 * 60_000;

export interface OrganisationOptions {
  port: OrganisationPort;
  organisationId: string;
  online: boolean;
}

export function useOrganisation({ port, organisationId, online }: OrganisationOptions) {
  const messages = useLanguage();
  const load = useCallback(
    (signal: AbortSignal) => port.read(organisationId, signal),
    [port, organisationId],
  );
  const { state, reload } = useLoad(load);
  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);
  const details = state.kind === "ready" ? state.value : null;
  const screen = useMemo(
    () => details && organisationScreen(details, messages),
    [details, messages],
  );
  return { state, screen, reload, online, staleAfter: online ? STALE_AFTER : undefined };
}

export type OrganisationWorkflow = ReturnType<typeof useOrganisation>;
