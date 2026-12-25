"use client";

import { usePathname, useRouter } from "next/navigation";
import {
  type ReactNode,
  type RefObject,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import type { ApiClient } from "../../lib/api/client";
import { useClock } from "../../lib/clock/ClockProvider";
import { type PageId, pages } from "../../lib/navigation/entries";
import { useOnline } from "../../lib/useOnline";
import { bookingAdapter } from "../booking/adapter";
import type { Draft, DraftStore } from "../booking/drafts";
import { useOutbox } from "../booking/useOutbox";
import { parcelDetailAdapter } from "../parcel-detail/adapter";
import { parcelListAdapter } from "../parcels/adapter";
import { noFilters } from "../parcels/model";
import { recipientsAdapter } from "../recipients/adapter";
import { labelAdapter } from "../label/adapter";
import { registrationAdapter } from "../registration/adapter";
import { returnsAdapter } from "../returns/adapter";
import { sellerHomeAdapter } from "../seller-home/adapter";
import type { CurrentSession } from "../session/SessionGate";
import type { useSession } from "../session/useSession";
import { AppShell } from "../shell/AppShell";
import { deviceCollectionArea } from "./collectionArea";
import { draftHref, firstRefused, syncState } from "./model";
import { WorkspaceContext, type Workspace as WorkspaceValue } from "./WorkspaceContext";

export interface WorkspaceProps {
  api: ApiClient;
  store: DraftStore;
  current: CurrentSession;
  session: ReturnType<typeof useSession>;
  /** Shared with the page that ends the session, which clears it before leaving. */
  work: RefObject<Draft | null>;
  notice: ReactNode;
  children: ReactNode;
}

function pageOf(pathname: string): PageId | null {
  const [, first = ""] = pathname.split("/");
  const found = Object.entries(pages).find(([, { path }]) => path === `/${first}`);
  return found ? (found[0] as PageId) : null;
}

export function Workspace(props: WorkspaceProps) {
  const { api, store, current, session, work, notice, children } = props;
  const clock = useClock();
  const router = useRouter();
  const pathname = usePathname();
  const online = useOnline();
  const { personId, currentOrganisationId: organisationId } = current;
  const organisation = current.organisations.find(({ id }) => id === organisationId);
  if (!organisation) throw new Error("The session names an organisation the person is not in");

  const owner = useMemo(() => ({ personId, organisationId }), [personId, organisationId]);
  const booking = useMemo(
    () => bookingAdapter(api, organisationId, clock),
    [api, organisationId, clock],
  );
  const parcelList = useMemo(
    () => parcelListAdapter(api, organisation.timeZone),
    [api, organisation.timeZone],
  );
  const parcelDetail = useMemo(() => parcelDetailAdapter(api), [api]);
  const recipients = useMemo(() => recipientsAdapter(api), [api]);
  const sellerHome = useMemo(() => sellerHomeAdapter(api), [api]);
  const returns = useMemo(() => returnsAdapter(api), [api]);
  const label = useMemo(() => labelAdapter(api), [api]);
  const registration = useMemo(() => registrationAdapter(api), [api]);
  const outbox = useOutbox({ store, book: booking.book, owner, online });
  const [filters, setFilters] = useState(noFilters);
  const [lastSyncedAt, setLastSyncedAt] = useState(current.asOf);
  const onSynced = useCallback(
    (asOf: number) => setLastSyncedAt((before) => Math.max(before, asOf)),
    [],
  );
  const collectionArea = useMemo(() => deviceCollectionArea(organisationId), [organisationId]);

  const save = useRef(outbox.save);
  useEffect(() => {
    save.current = outbox.save;
  });
  useEffect(
    () => () => {
      // Changing organisation or losing the session must not lose what was typed.
      if (work.current) save.current(work.current);
      work.current = null;
    },
    [work],
  );

  const { drafts, sending, sent, elsewhere } = outbox;
  const sync = syncState({ online, drafts, sending, sent, elsewhere, lastSyncedAt });
  const value: WorkspaceValue = {
    organisation,
    parcelList,
    parcelDetail,
    booking,
    recipients,
    sellerHome,
    returns,
    label,
    registration,
    outbox,
    online,
    filters,
    setFilters,
    onSynced,
    work,
    collectionArea,
    reloadSession: session.reload,
  };

  return (
    <WorkspaceContext value={value}>
      <AppShell
        session={{
          personName: current.personName,
          organisations: current.organisations,
          currentOrganisationId: organisationId,
          supportPhone: null,
        }}
        sync={sync}
        currentPage={pageOf(pathname)}
        onOpenRefused={() => {
          const refused = firstRefused(drafts);
          if (refused) router.push(draftHref(refused.id));
        }}
        switchOrganisation={(id) => void session.switchOrganisation(id)}
        signOut={() => void session.signOut()}
      >
        {notice}
        {children}
      </AppShell>
    </WorkspaceContext>
  );
}
