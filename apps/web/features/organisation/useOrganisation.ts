"use client";

import { useCallback, useMemo } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useOnlineLoad } from "../../lib/useOnlineLoad";
import { organisationScreen } from "./model";
import type { OrganisationPort } from "./port";

export interface OrganisationOptions {
  port: OrganisationPort;
  organisationId: string;
  online: boolean;
  /** Said once, on coming back from the form. */
  isJustSaved?: boolean;
}

export function useOrganisation(options: OrganisationOptions) {
  const { port, organisationId, online, isJustSaved = false } = options;
  const messages = useLanguage();
  const load = useCallback(
    (signal: AbortSignal) => port.read(organisationId, signal),
    [port, organisationId],
  );
  const { state, reload, staleAfter } = useOnlineLoad(load, online);
  const details = state.kind === "ready" ? state.value : null;
  const screen = useMemo(
    () => details && organisationScreen(details, messages),
    [details, messages],
  );
  return {
    state,
    screen,
    reload,
    online,
    staleAfter,
    isJustSaved,
    organisationId,
    sendDocument: port.sendDocument,
  };
}

export type OrganisationWorkflow = ReturnType<typeof useOrganisation>;
