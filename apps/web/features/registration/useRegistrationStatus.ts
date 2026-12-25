"use client";

import { useCallback, useEffect, useRef } from "react";

import { useLoad } from "../../lib/useLoad";
import type { RegistrationPort } from "./port";
import { useDocuments } from "./useDocuments";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;

export interface RegistrationStatusOptions {
  port: RegistrationPort;
  organisationId: string;
  online: boolean;
}

export function useRegistrationStatus(options: RegistrationStatusOptions) {
  const { port, organisationId, online } = options;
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
  const documents = useDocuments(port.sendDocument, reload);
  return {
    state,
    reload,
    online,
    staleAfter: online ? STALE_AFTER : undefined,
    documents,
    sendAgain: () => void documents.send(organisationId),
  };
}

export type RegistrationStatusWorkflow = ReturnType<typeof useRegistrationStatus>;
