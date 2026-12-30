"use client";

import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { createApiClient } from "../../lib/api/client";
import { useClock } from "../../lib/clock/ClockProvider";
import { HOME_PATH, SIGN_IN_PATH, signInHref } from "../../lib/navigation/returnPath";
import { useOnline } from "../../lib/useOnline";
import { registrationAdapter } from "../registration/adapter";
import { Register } from "../registration/Register";
import { sessionAdapter } from "../session/adapter";
import { OpenElsewhere } from "../session/OpenElsewhere";
import { announceSessionChange } from "../session/sessionChannel";
import { SessionGate } from "../session/SessionGate";
import { useSession } from "../session/useSession";
import { ClearDevice } from "../shell/ClearDevice";
import { nothingHeld } from "../shell/useShell";
import { forgetCollectionAreas } from "./collectionArea";
import { openDeviceDrafts } from "./deviceStore";
import { Workspace } from "./Workspace";

export interface PortalProps {
  /** Null while the notice about people's information is closed. */
  privacyHref?: string | null;
  children: ReactNode;
}

/** Where the portal is put together: one API client, one session, one organisation at a time. */
export function Portal({ privacyHref = null, children }: PortalProps) {
  const clock = useClock();
  const router = useRouter();
  const pathname = usePathname();
  const reload = useRef<() => void>(() => undefined);
  const person = useRef<string | null>(null);

  const [tools] = useState(() => ({
    clock,
    fetch: async (...request: Parameters<typeof fetch>) => {
      const response = await fetch(...request);
      const isSession = String(request[0]).endsWith("/session");
      if (response.status === 401 && !isSession) reload.current();
      return response;
    },
  }));
  const [api] = useState(() => createApiClient(tools));
  const [store] = useState(() => openDeviceDrafts(clock));
  const port = useMemo(() => sessionAdapter(api), [api]);
  const registration = useMemo(() => registrationAdapter(api), [api]);
  const online = useOnline();

  const forgetAndLeave = useCallback(() => {
    if (person.current) store.removeAllOf(person.current);
    forgetCollectionAreas();
    router.replace(SIGN_IN_PATH);
  }, [store, router]);
  const session = useSession({ port, onSignedOut: forgetAndLeave });
  const { state, reload: reloadSession, whenBack, elsewhere } = session;
  const personId = state.kind === "ready" ? state.value.personId : null;
  const shownId = state.kind === "ready" ? state.value.currentOrganisationId : null;
  const shownApi = useMemo(
    () =>
      shownId === null
        ? api
        : createApiClient({ ...tools, shown: { id: shownId, onChanged: reloadSession, whenBack } }),
    [api, tools, shownId, reloadSession, whenBack],
  );
  useEffect(() => {
    reload.current = reloadSession;
    if (personId) person.current = personId;
  }, [reloadSession, personId]);
  useEffect(() => store.tidy(), [store]);
  useEffect(() => {
    if (!personId) return;
    store.arrive(personId);
    forgetCollectionAreas(personId);
  }, [store, personId]);
  const goToSignIn = useCallback(
    () => router.replace(signInHref(`${pathname}${window.location.search}`)),
    [router, pathname],
  );

  return (
    <SessionGate
      session={session}
      port={port}
      online={online}
      onSignedOut={goToSignIn}
      clearDevice={
        <ClearDevice
          holdings={() => (personId ? store.holdings(personId) : nothingHeld)}
          onClear={() => {
            if (personId) store.removeAllOf(personId);
            forgetCollectionAreas();
            router.replace(HOME_PATH);
          }}
        />
      }
      registration={(leave) => (
        <Register
          port={registration}
          online={online}
          onLeave={leave}
          privacyHref={privacyHref}
          onRegistered={(organisationId) => {
            router.replace(HOME_PATH);
            void session.switchOrganisation(organisationId);
          }}
        />
      )}
    >
      {(current, notice) => (
        <Workspace
          key={`${current.personId}:${current.currentOrganisationId}`}
          api={shownApi}
          store={store}
          current={current}
          session={session}
          sessionPort={port}
          onSignedOutEverywhere={() => {
            forgetAndLeave();
            announceSessionChange();
          }}
          notice={
            <>
              {notice}
              <OpenElsewhere elsewhere={elsewhere} />
            </>
          }
        >
          {children}
        </Workspace>
      )}
    </SessionGate>
  );
}
