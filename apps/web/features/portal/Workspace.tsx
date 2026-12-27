"use client";

import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useCallback, useMemo, useState } from "react";

import type { ApiClient } from "../../lib/api/client";
import { useClock } from "../../lib/clock/ClockProvider";
import {
  closedPages,
  FIND_PATH,
  type PageId,
  pages,
  TILL_PATH,
} from "../../lib/navigation/entries";
import { canOpen, isOurStaff } from "../../lib/navigation/menu";
import { useOnline } from "../../lib/useOnline";
import { bookingAdapter } from "../booking/adapter";
import type { DraftStore } from "../booking/drafts";
import { FindBar } from "../find/FindBar";
import { useWaiting } from "../approvals/useWaiting";
import { useOutbox } from "../booking/useOutbox";
import { parcelDetailAdapter } from "../parcel-detail/adapter";
import { parcelListAdapter } from "../parcels/adapter";
import { noFilters } from "../parcels/model";
import { recipientsAdapter } from "../recipients/adapter";
import type { RecipientDone } from "../recipients/useRecipientList";
import { labelAdapter } from "../label/adapter";
import { organisationAdapter } from "../organisation/adapter";
import { payOnDeliveryAdapter } from "../pay-on-delivery/adapter";
import { registrationAdapter } from "../registration/adapter";
import { returnsAdapter } from "../returns/adapter";
import { sellerHomeAdapter } from "../seller-home/adapter";
import type { CurrentSession } from "../session/SessionGate";
import type { useSession } from "../session/useSession";
import { AppShell } from "../shell/AppShell";
import { tillAdapter } from "../till/adapter";
import { deviceCollectionArea } from "./collectionArea";
import { draftHref, firstRefused, syncState } from "./model";
import { WorkspaceContext, type Workspace as WorkspaceValue } from "./WorkspaceContext";

export interface WorkspaceProps {
  api: ApiClient;
  store: DraftStore;
  current: CurrentSession;
  session: ReturnType<typeof useSession>;
  notice: ReactNode;
  children: ReactNode;
}

function pageOf(pathname: string): PageId | null {
  const [, first = ""] = pathname.split("/");
  const found = Object.entries(pages).find(([, { path }]) => path === `/${first}`);
  return found ? (found[0] as PageId) : null;
}

export function Workspace(props: WorkspaceProps) {
  const { api, store, current, session, notice, children } = props;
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
  const { permissions } = organisation;
  const isStaff = isOurStaff(permissions);
  const waiting = useWaiting({ api, permissions, personId, pathname });
  const seesTill = canOpen("organisation", permissions);
  const answersPayments = canOpen("payOnDelivery", permissions);
  const sellerHome = useMemo(
    () => sellerHomeAdapter(api, { answersPayments, seesTill }),
    [api, answersPayments, seesTill],
  );
  const payOnDelivery = useMemo(
    () => payOnDeliveryAdapter(api, { personId, seesTill }),
    [api, personId, seesTill],
  );
  const till = useMemo(() => tillAdapter(api), [api]);
  const organisationDetails = useMemo(() => organisationAdapter(api), [api]);
  const returns = useMemo(() => returnsAdapter(api), [api]);
  const label = useMemo(() => labelAdapter(api), [api]);
  const registration = useMemo(() => registrationAdapter(api), [api]);
  const outbox = useOutbox({ store, book: booking.book, owner, online });
  const [filters, setFilters] = useState(noFilters);
  const [lookingFor, setLookingFor] = useState({ text: "", turn: 0 });
  const [recipientDone, setRecipientDone] = useState<RecipientDone | null>(null);
  const [lastSyncedAt, setLastSyncedAt] = useState(current.asOf);
  const onSynced = useCallback(
    (asOf: number) => setLastSyncedAt((before) => Math.max(before, asOf)),
    [],
  );
  const collectionArea = useMemo(() => deviceCollectionArea(owner), [owner]);

  const { drafts, sending, sent, elsewhere } = outbox;
  const sync = syncState({ online, drafts, sending, sent, elsewhere, lastSyncedAt });
  const value: WorkspaceValue = {
    api,
    personId,
    organisation,
    parcelList,
    parcelDetail,
    booking,
    recipients,
    sellerHome,
    returns,
    payOnDelivery,
    till,
    organisationDetails,
    tillHref: seesTill ? TILL_PATH : null,
    label,
    registration,
    outbox,
    online,
    filters,
    setFilters,
    onSynced,
    lookingFor,
    collectionArea,
    recipientDone,
    setRecipientDone,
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
        holdings={outbox.holdings}
        currentPage={pageOf(pathname)}
        closedPages={closedPages}
        {...(isStaff
          ? {
              badges: waiting,
              tools: (
                <FindBar
                  onFind={(text) => {
                    setLookingFor(({ turn }) => ({ text, turn: turn + 1 }));
                    router.push(FIND_PATH);
                  }}
                />
              ),
            }
          : {})}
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
