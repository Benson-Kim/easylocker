"use client";

import dynamic from "next/dynamic";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { createApiClient } from "../../lib/api/client";
import { useClock } from "../../lib/clock/ClockProvider";
import { arrive, forgetTyped } from "../../lib/kept/typed";
import { HOME_PATH, SIGN_IN_PATH, signInHref } from "../../lib/navigation/returnPath";
import { useOnline } from "../../lib/useOnline";
import { invitationsAdapter } from "../invitations/adapter";
import { registrationAdapter } from "../registration/adapter";
import { Register } from "../registration/Register";
import { sessionAdapter } from "../session/adapter";
import { SessionGate } from "../session/SessionGate";
import { useSession } from "../session/useSession";
import { ClearDevice } from "../shell/ClearDevice";
import { nothingHeld } from "../shell/useShell";
import { forgetCollectionAreas } from "./collectionArea";
import { openDeviceDrafts } from "./deviceStore";
import { Workspace } from "./Workspace";

/** Kept out of the first download, because hardly anyone is invited. */
const Invitations = dynamic(() =>
  import("../invitations/Invitations").then((one) => one.Invitations),
);

/** Where the portal is put together: one API client, one session, one organisation at a time. */
export function Portal({ children }: { children: ReactNode }) {
  const clock = useClock();
  const router = useRouter();
  const pathname = usePathname();
  const reload = useRef<() => void>(() => undefined);
  const person = useRef<string | null>(null);

  const [api] = useState(() =>
    createApiClient({
      clock,
      fetch: async (...request) => {
        const response = await fetch(...request);
        const isSession = String(request[0]).endsWith("/session");
        if (response.status === 401 && !isSession) reload.current();
        return response;
      },
    }),
  );
  const [store] = useState(() => openDeviceDrafts(clock));
  const port = useMemo(() => sessionAdapter(api), [api]);
  const registration = useMemo(() => registrationAdapter(api), [api]);
  const answering = useMemo(() => invitationsAdapter(api), [api]);
  const online = useOnline();

  const session = useSession({
    port,
    onSignedOut: () => {
      if (person.current) store.removeAllOf(person.current);
      forgetCollectionAreas();
      forgetTyped();
      router.replace(SIGN_IN_PATH);
    },
    onLeftElsewhere: forgetTyped,
  });
  const { state, reload: reloadSession } = session;
  const personId = state.kind === "ready" ? state.value.personId : null;
  useEffect(() => {
    reload.current = reloadSession;
    if (personId) person.current = personId;
  }, [reloadSession, personId]);
  useEffect(() => store.tidy(), [store]);
  useEffect(() => {
    if (!personId) return;
    store.arrive(personId);
    forgetCollectionAreas(personId);
    arrive(personId, clock());
  }, [store, personId, clock]);
  const lastPath = useRef(pathname);
  useEffect(() => {
    if (lastPath.current !== pathname && pathname !== SIGN_IN_PATH) forgetTyped();
    lastPath.current = pathname;
  }, [pathname]);
  const goToSignIn = useCallback(
    () => router.replace(signInHref(`${pathname}${window.location.search}`)),
    [router, pathname],
  );

  return (
    <SessionGate
      session={session}
      onSignedOut={goToSignIn}
      clearDevice={
        <ClearDevice
          holdings={() => (personId ? store.holdings(personId) : nothingHeld)}
          onClear={() => {
            if (personId) store.removeAllOf(personId);
            forgetCollectionAreas();
            forgetTyped();
            router.replace(HOME_PATH);
          }}
        />
      }
      invited={({ invitations }) => (
        <Invitations
          port={answering}
          invitations={invitations}
          online={online}
          onAnswered={reloadSession}
          onSignInAgain={() => void session.signOut()}
          onPasswordSet={() => router.replace(SIGN_IN_PATH)}
        />
      )}
      registration={(leave) => (
        <Register
          port={registration}
          online={online}
          onLeave={leave}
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
          api={api}
          store={store}
          current={current}
          session={session}
          notice={notice}
        >
          {children}
        </Workspace>
      )}
    </SessionGate>
  );
}
