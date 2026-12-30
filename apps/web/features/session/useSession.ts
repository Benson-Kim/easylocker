"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useClock } from "../../lib/clock/ClockProvider";
import { type LoadState, useLoad } from "../../lib/useLoad";
import type { HeldOrganisation, SessionPort, SignedInSession } from "./port";
import { announceSessionChange, onSessionChange } from "./sessionChannel";

const REREAD_AFTER_MS = 60_000;

export interface SessionOptions {
  port: SessionPort;
  /** Called once the server has ended the session, before anything else changes. */
  onSignedOut: () => void;
}

interface Elsewhere {
  shown: HeldOrganisation;
  opened: HeldOrganisation;
  /** False when the person is no longer in the organisation this page shows. */
  canGoBack: boolean;
}

/** Another tab moved the session of the same person to another organisation. */
function openElsewhere(held: SignedInSession, now: SignedInSession): Elsewhere | null {
  const find = ({ organisations }: SignedInSession, id: string | null) =>
    organisations.find((one) => one.id === id);
  const shown = find(held, held.currentOrganisationId);
  const opened = find(now, now.currentOrganisationId);
  if (!shown || !opened || shown.id === opened.id || held.personId !== now.personId) return null;
  return { shown, opened, canGoBack: find(now, shown.id) !== undefined };
}

export function useSession({ port, onSignedOut }: SessionOptions) {
  const clock = useClock();
  const { state: loaded, reload } = useLoad(port.load);
  const [switched, setSwitched] = useState<SignedInSession | null>(null);

  const isSwitchNewer =
    switched !== null && (loaded.kind !== "ready" || switched.asOf >= loaded.value.asOf);
  const live: LoadState<SignedInSession> =
    isSwitchNewer && loaded.kind !== "failed" ? { kind: "ready", value: switched } : loaded;

  const now = live.kind === "ready" ? live.value : null;
  /** What this page shows. Only the person moves it to another organisation, on this page. */
  const [held, setHeld] = useState<SignedInSession | null>(null);
  const elsewhere = now && held ? openElsewhere(held, now) : null;
  if (now && now !== held && !elsewhere) setHeld(now);
  const state: LoadState<SignedInSession> =
    elsewhere && held ? { kind: "ready", value: held } : live;

  const asOf = now?.asOf ?? null;
  const lastAsOf = useRef(asOf);
  useEffect(() => {
    lastAsOf.current = asOf;
  });
  useEffect(() => {
    const onVisible = () => {
      const isOld = lastAsOf.current !== null && clock() - lastAsOf.current > REREAD_AFTER_MS;
      if (document.visibilityState === "visible" && isOld) reload();
    };
    document.addEventListener("visibilitychange", onVisible);
    const stop = onSessionChange(reload);
    return () => {
      document.removeEventListener("visibilitychange", onVisible);
      stop();
    };
  }, [clock, reload]);

  const waiting = useRef(new Set<() => void>());
  const shownId = state.kind === "ready" ? state.value.currentOrganisationId : null;
  useEffect(() => {
    if (!now || now.currentOrganisationId !== shownId) return;
    for (const goOn of waiting.current) goOn();
    waiting.current.clear();
  }, [now, shownId]);
  const whenBack = useCallback(
    (signal: AbortSignal) =>
      new Promise<void>((resolve, reject) => {
        waiting.current.add(resolve);
        signal.addEventListener("abort", () => {
          waiting.current.delete(resolve);
          reject(signal.reason as Error);
        });
      }),
    [],
  );

  const onSwitched = (session: SignedInSession) => {
    setSwitched(session);
    setHeld(session);
    announceSessionChange();
  };
  const switching = useMutation(port.switchOrganisation, onSwitched);
  /** On its own, because the page must stay as it is while the answer is on its way. */
  const returning = useMutation(port.switchOrganisation, onSwitched);
  const leave = useCallback((_: null, key: string) => port.signOut(key), [port]);
  const signingOut = useMutation(leave, () => {
    onSignedOut();
    announceSessionChange();
  });

  return {
    state,
    reload,
    switchOrganisation: switching.run,
    signOut: useCallback(() => signingOut.run(null), [signingOut.run]),
    switching: switching.state,
    signingOut: signingOut.state,
    whenBack,
    elsewhere: elsewhere && {
      ...elsewhere,
      returning: returning.state,
      goBack: () => void returning.run(elsewhere.shown.id),
      open: () => setHeld(now),
    },
  };
}
