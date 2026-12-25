"use client";

import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { createApiClient } from "../../lib/api/client";
import { useClock } from "../../lib/clock/ClockProvider";
import { HOME_PATH, SIGN_IN_PATH, signInHref } from "../../lib/navigation/returnPath";
import type { Draft } from "../booking/drafts";
import { deviceDrafts } from "../booking/draftStorage";
import { useOnline } from "../../lib/useOnline";
import { registrationAdapter } from "../registration/adapter";
import { Register } from "../registration/Register";
import { sessionAdapter } from "../session/adapter";
import { SessionGate } from "../session/SessionGate";
import { useSession } from "../session/useSession";
import { forgetCollectionAreas } from "./collectionArea";
import { Workspace } from "./Workspace";

/** Where the portal is put together: one API client, one session, one organisation at a time. */
export function Portal({ children }: { children: ReactNode }) {
  const clock = useClock();
  const router = useRouter();
  const pathname = usePathname();
  const reload = useRef<() => void>(() => undefined);
  const work = useRef<Draft | null>(null);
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
  const [store] = useState(() =>
    deviceDrafts(
      () => window.localStorage,
      typeof window === "undefined" ? new EventTarget() : window,
    ),
  );
  const port = useMemo(() => sessionAdapter(api), [api]);
  const registration = useMemo(() => registrationAdapter(api), [api]);
  const online = useOnline();

  const session = useSession({
    port,
    onSignedOut: () => {
      work.current = null;
      if (person.current) store.removeAllOf(person.current);
      forgetCollectionAreas();
      router.replace(SIGN_IN_PATH);
    },
  });
  const { state, reload: reloadSession } = session;
  const personId = state.kind === "ready" ? state.value.personId : null;
  useEffect(() => {
    reload.current = reloadSession;
    if (personId) person.current = personId;
  }, [reloadSession, personId]);
  const goToSignIn = useCallback(() => router.replace(signInHref(pathname)), [router, pathname]);

  return (
    <SessionGate
      session={session}
      onSignedOut={goToSignIn}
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
          work={work}
          notice={notice}
        >
          {children}
        </Workspace>
      )}
    </SessionGate>
  );
}
