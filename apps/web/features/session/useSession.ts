"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useClock } from "../../lib/clock/ClockProvider";
import { type LoadState, useLoad } from "../../lib/useLoad";
import type { SessionPort, SignedInSession } from "./port";
import { announceSessionChange, onSessionChange } from "./sessionChannel";

const REREAD_AFTER_MS = 60_000;

export interface SessionOptions {
  port: SessionPort;
  /** Called once the server has ended the session, before anything else changes. */
  onSignedOut: () => void;
  /** Called when the person signed out in another tab, before this one finds out. */
  onLeftElsewhere: () => void;
}

export function useSession({ port, onSignedOut, onLeftElsewhere }: SessionOptions) {
  const clock = useClock();
  const { state: loaded, reload } = useLoad(port.load);
  const [switched, setSwitched] = useState<SignedInSession | null>(null);

  const isSwitchNewer =
    switched !== null && (loaded.kind !== "ready" || switched.asOf >= loaded.value.asOf);
  const state: LoadState<SignedInSession> =
    isSwitchNewer && loaded.kind !== "failed" ? { kind: "ready", value: switched } : loaded;

  const asOf = state.kind === "ready" ? state.value.asOf : null;
  const lastAsOf = useRef(asOf);
  const leftElsewhere = useRef(onLeftElsewhere);
  useEffect(() => {
    leftElsewhere.current = onLeftElsewhere;
    lastAsOf.current = asOf;
  });
  useEffect(() => {
    const onVisible = () => {
      const isOld = lastAsOf.current !== null && clock() - lastAsOf.current > REREAD_AFTER_MS;
      if (document.visibilityState === "visible" && isOld) reload();
    };
    document.addEventListener("visibilitychange", onVisible);
    const stop = onSessionChange((news) => {
      if (news === "signedOut") leftElsewhere.current();
      reload();
    });
    return () => {
      document.removeEventListener("visibilitychange", onVisible);
      stop();
    };
  }, [clock, reload]);

  const switching = useMutation(port.switchOrganisation, (session) => {
    setSwitched(session);
    announceSessionChange();
  });
  const leave = useCallback((_: null, key: string) => port.signOut(key), [port]);
  const signingOut = useMutation(leave, () => {
    onSignedOut();
    announceSessionChange("signedOut");
  });

  return {
    state,
    reload,
    switchOrganisation: switching.run,
    signOut: useCallback(() => signingOut.run(null), [signingOut.run]),
    switching: switching.state,
    signingOut: signingOut.state,
  };
}
