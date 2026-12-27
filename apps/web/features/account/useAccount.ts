"use client";

import { useState } from "react";

import type { WriteTrouble } from "../../components/WriteProblem";
import { useMutation } from "../../lib/api/useMutation";
import { useOnlineLoad } from "../../lib/useOnlineLoad";
import type { Holdings } from "../shell/model";
import type { AccountPort } from "./port";

export interface AccountOptions {
  port: AccountPort;
  online: boolean;
  organisationName: string;
  roles: readonly string[];
  /** What only this device has, and what signing out would delete. */
  holdings: () => Holdings;
  /** After the server has ended every sign-in. */
  onSignedOut: () => void;
  startsAsking?: boolean;
}

export function useAccount(options: AccountOptions) {
  const { port, online, organisationName, roles, holdings, onSignedOut } = options;
  const { startsAsking = false } = options;
  const { state, reload, staleAfter } = useOnlineLoad(port.read, online);
  const [held, setHeld] = useState<Holdings | null>(() => (startsAsking ? holdings() : null));
  const [isAsking, setIsAsking] = useState(startsAsking);
  const ending = useMutation(port.signOutEverywhere, () => {
    setIsAsking(false);
    onSignedOut();
  });
  const failure = ending.state.kind === "failed" ? ending.state.failure : null;
  const trouble: WriteTrouble | null = failure
    ? failure.isRefusal
      ? { kind: "broken", reference: failure.problem.reference }
      : { kind: "unknown", isAction: true }
    : null;
  return {
    state,
    reload,
    online,
    staleAfter,
    organisationName,
    roles,
    details: port.details,
    devices: port.devices,
    everywhere: {
      held,
      isAsking,
      trouble,
      isBusy: ending.state.kind === "running",
      ask: () => {
        ending.reset();
        setHeld(holdings());
        setIsAsking(true);
      },
      close: () => setIsAsking(false),
      confirm: () => void ending.run(null),
    },
  };
}

export type AccountWorkflow = ReturnType<typeof useAccount>;
