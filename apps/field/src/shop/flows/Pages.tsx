import { useEffect, useState } from "react";

import {
  ClockPage,
  MyRecordPage,
  NoticesPage,
  OneRecordPage,
  RecordsPage,
  SettingsPage,
  useSaving,
  WhatPage,
} from "../../app/flows/CommonPages";
import { Changes } from "../../app/flows/Changes";
import { PassOn } from "../../app/flows/PassOn";
import { Scan } from "../../app/flows/Scan";
import { UnlessItStays } from "../../app/flows/Stays";
import { offerIn, TakeOver } from "../../app/flows/TakeOver";
import { Loading } from "../../app/flows/Small";
import { useAlarm } from "../../app/useAlarm";
import { useFeel, useOnline, useStatus } from "../../app/useWork";
import { useText } from "../../i18n/translate";
import { BatteryLow, type Held } from "../../screens/home";
import { NotAvailable } from "../../screens/jobs";
import { Help } from "../../screens/me";
import {
  CannotFind,
  FindParcel,
  type Hours,
  type LostState,
  OneParcel,
  placeWords,
  PutOnShelf,
  ShelfPicker,
  shelfWords,
  ShopHours,
  ShopList,
  ShopMore,
  ShopToday,
  stageOf,
  UnknownHere,
} from "../../screens/shop/counter";
import { DeadPhone, ListToCopy } from "../../screens/paper";
import { OnHold } from "../../screens/shop/handOut";
import { LeavePhone } from "../../screens/shop/people";
import { RidersToday } from "../../screens/shop/riders";
import type { PlaceState } from "../../server/places";
import { Button } from "../../ui/basics";
import { isSameDay } from "../closing";
import type { ShopRoute } from "../route";
import type { ShopParcel } from "../shopDesk";
import { useCounter, useShop } from "../useShop";
import { EndDay } from "./EndDay";
import { HandOut } from "./HandOut";
import { FromSeller, SellerBack } from "./SellerSide";

const STALE_MS = 12 * 3_600_000;

export function ShopPage(props: { readonly route: ShopRoute }) {
  const { route } = props;
  const { go } = useShop();
  switch (route.name) {
    case "today":
      return <TodayPage />;
    case "parcels":
      return <ListPage {...route} />;
    case "riders":
      return <RidersPage />;
    case "more":
      return <MorePage />;
    case "scan":
      return <ScanPage />;
    case "find":
      return <FindPage />;
    case "parcel":
      return (
        <UnlessItStays parcelId={route.parcelId}>
          <ParcelPage {...route} />
        </UnlessItStays>
      );
    case "unknown":
      return <UnknownPage number={route.number} />;
    case "shelf":
      return <ShelfPage parcelIds={route.parcelIds} />;
    case "lost":
      return <LostPage parcelId={route.parcelId} />;
    case "receive":
      return <ReceivePage {...route} />;
    case "toRider":
      return <ToRiderPage {...route} />;
    case "handOut":
      return (
        <UnlessItStays parcelId={route.parcelId}>
          <HandOut {...route} />
        </UnlessItStays>
      );
    case "sellerBack":
      return (
        <UnlessItStays parcelId={route.parcelId}>
          <SellerBack {...route} />
        </UnlessItStays>
      );
    case "fromSeller":
      return <FromSeller />;
    case "holds":
      return <HoldsPage />;
    case "hours":
      return <HoursPage />;
    case "endDay":
      return <EndDay />;
    case "records":
      return <RecordsPage />;
    case "clock":
      return <ClockPage />;
    case "myRecord":
      return <MyRecordPage />;
    case "record":
      return <OneRecordPage sequence={route.sequence} />;
    case "notices":
      return <NoticesPage onParcel={(parcelId) => go.open({ name: "parcel", parcelId })} />;
    case "settings":
      return <SettingsPage />;
    case "signOut":
      return <LeavePage />;
    case "what":
      return <WhatPage isFirstTime={false} />;
    case "help":
      return <HelpPage kind={route.kind} />;
    case "paper":
      return (
        <DeadPhone side="SHOP" onCopy={() => go.open({ name: "copyList" })} onBack={go.back} />
      );
    case "copyList":
      return <CopyPage />;
    case "duty":
      return null;
  }
}

const MINUTE = 60_000;
const NAIROBI_MS = 3 * 3_600_000;
const DAY_MS = 86_400_000;
const EVENING_MIN = 60;

const clockOf = (minutes: number) =>
  `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;

/** Today's hours, in Kenya. A day named by the shop counts more than the week. */
export function hoursNow(place: PlaceState, nowMs: number): Hours & { readonly left: number } {
  const local = nowMs + NAIROBI_MS;
  const minute = Math.floor((local % DAY_MS) / MINUTE);
  const at = new Date(local);
  const day = at.toISOString().slice(0, 10);
  const special = place.special.find((one) => one.day === day);
  const open = special ? special.open : (place.week[(at.getUTCDay() + 6) % 7] ?? null);
  if (open === null || minute >= open.closes) return { state: "CLOSED_TODAY", at: null, left: 0 };
  if (minute < open.opens) {
    return { state: "CLOSED_NOW", at: clockOf(open.opens), left: Number.POSITIVE_INFINITY };
  }
  return { state: "OPEN", at: clockOf(open.closes), left: open.closes - minute };
}

/** With no hours known, the evening begins when most shops still have an hour to go. */
const EVENING_WITHOUT_HOURS = 19 * 60;

function TodayPage() {
  const { desk, clock, go } = useShop();
  const view = useCounter();
  const { lastSync, pendingCount, deviceStatus } = useStatus();
  const isOnline = useOnline();
  const now = clock.nowMs();
  const hours = view.place?.state === "OK" ? hoursNow(view.place.value, now) : null;
  const minute = Math.floor(((now + NAIROBI_MS) % DAY_MS) / MINUTE);
  const isEvening = hours === null ? minute >= EVENING_WITHOUT_HOURS : hours.left <= EVENING_MIN;
  const { closedMs } = view.days;
  const stages = view.here.map((parcel) => stageOf(parcel, now));
  return (
    <ShopToday
      name={desk.place.name}
      here={view.isRead ? view.here.length : null}
      noShelf={view.here.filter(({ shelf }) => shelf === null).length}
      expected={view.expected.length}
      holds={view.holds}
      late={stages.filter((stage) => stage === "LATE").length}
      lastDay={stages.filter((stage) => stage === "LAST_DAY").length}
      unconfirmed={view.unconfirmed.length}
      changes={<Changes onParcel={(parcelId) => go.open({ name: "parcel", parcelId })} />}
      refused={view.refused}
      notFound={view.notFound}
      numberOf={(parcelId) => desk.numberOf(parcelId)}
      place={view.place}
      hours={hours}
      isOnline={isOnline}
      isStale={lastSync !== null && pendingCount > 0 && now - lastSync.atMs > STALE_MS}
      isPaused={deviceStatus === "SUSPENDED"}
      isEvening={isEvening}
      closedAtMs={closedMs !== null && isSameDay(closedMs, now) ? closedMs : null}
      onScan={() => go.open({ name: "scan" })}
      onCustomer={() => go.open({ name: "find" })}
      onList={(filter) => go.open({ name: "parcels", filter })}
      onHolds={() => go.open({ name: "holds" })}
      onRefused={({ release, takeSequence }) =>
        go.open({ name: "record", sequence: release?.sequence ?? takeSequence })
      }
      onLookAgain={(parcelId) => go.open({ name: "parcel", parcelId })}
      onEndDay={() => go.open({ name: "endDay" })}
      onSend={() => desk.wake()}
    />
  );
}

function ListPage(props: Extract<ShopRoute, { name: "parcels" }>) {
  const { go } = useShop();
  const { t } = useText();
  const view = useCounter();
  const [filter, setFilter] = useState(props.filter ?? "ALL");
  if (!view.isRead) return <Loading title={t("tab.parcels")} />;
  const { details } = view;
  return (
    <ShopList
      parcels={view.here}
      filter={filter}
      lost={new Set(view.notFound.map(({ parcelId }) => parcelId))}
      asOfMs={details?.state === "OK" ? details.asOfMs : null}
      onFilter={setFilter}
      onOpen={({ parcelId }) => go.open({ name: "parcel", parcelId })}
      onFind={() => go.open({ name: "find" })}
      onScan={() => go.open({ name: "scan" })}
    />
  );
}

function FindPage() {
  const { go } = useShop();
  const view = useCounter();
  return (
    <FindParcel
      parcels={view.here}
      onFound={({ parcelId }) => go.swap({ name: "parcel", parcelId })}
      onScan={() => go.swap({ name: "scan" })}
      onBack={go.back}
    />
  );
}

/** One scanner for everything: what it sees decides what comes next. */
function ScanPage() {
  const { desk, phone, go } = useShop();
  const { t } = useText();
  const feel = useFeel();
  return (
    <Scan
      title={t("counter.scan")}
      prompt={t("counter.scan.what")}
      onBack={go.back}
      onText={(ticket) => {
        if (offerIn(ticket, "SHOP", desk.me.id) === null) return false;
        go.swap({ name: "receive", ticket });
        return true;
      }}
      onNumber={(number) => {
        const parcelId = desk.parcelIdOf(number);
        const parcel = parcelId === null ? null : desk.parcel(parcelId);
        feel(parcel === null ? "WRONG" : "RIGHT");
        go.swap(
          parcel === null
            ? { name: "unknown", number }
            : { name: "parcel", parcelId: parcel.parcelId, scannedAt: phone.elapsedMs() },
        );
      }}
    />
  );
}

function ParcelPage(props: Extract<ShopRoute, { name: "parcel" }>) {
  const { parcelId } = props;
  const { desk, go } = useShop();
  const { t } = useText();
  const view = useCounter();
  const isOnline = useOnline();
  const [takenBy, setTakenBy] = useState<string | null>(null);
  const parcel = desk.parcel(parcelId);
  const event = parcel?.custody?.takeSequence ?? null;
  useEffect(() => {
    if (event === null) return;
    void desk.nameOn(event).then(setTakenBy, () => undefined);
  }, [desk, event]);
  const isToGive = view.toGive.some(({ custody }) => custody.parcelId === parcelId);
  useEffect(() => {
    if (isToGive) go.swap({ name: "handOut", parcelId });
  }, [isToGive, go, parcelId]);
  if (parcel === null) {
    const number = desk.numberOf(parcelId);
    if (number !== null) return <UnknownPage number={number} />;
    return <NotAvailable title={t("parcel.number")} line={t("one.unknown")} onBack={go.back} />;
  }
  const scanned = props.scannedAt === undefined ? {} : { scannedAt: props.scannedAt };
  return (
    <OneParcel
      parcel={parcel}
      takenBy={takenBy}
      isLost={view.notFound.some((one) => one.parcelId === parcelId)}
      isOnline={isOnline}
      onCustomer={() => go.swap({ name: "handOut", parcelId, ...scanned })}
      onSeller={() => go.swap({ name: "sellerBack", parcelId, ...scanned })}
      onTake={() => go.swap({ name: "receive" })}
      onShelf={() => go.open({ name: "shelf", parcelIds: [parcelId] })}
      onLost={() => go.open({ name: "lost", parcelId })}
      onFound={() => desk.sayFound(parcelId)}
      onBack={go.back}
    />
  );
}

const TO = { RECIPIENT: "customer", RIDER: "rider", SELLER: "seller" } as const;

function UnknownPage(props: { readonly number: string }) {
  const { desk, go } = useShop();
  const view = useCounter();
  const parcelId = desk.parcelIdOf(props.number);
  const gone = [...view.givenToday, ...view.unconfirmed.map(({ custody }) => custody)].find(
    (one) => one.parcelId === parcelId,
  );
  const kind = gone?.release?.to.kind;
  const to = kind !== undefined && kind in TO ? TO[kind as keyof typeof TO] : null;
  return (
    <UnknownHere
      number={props.number}
      gone={gone?.release && to ? { to, atMs: gone.release.atMs } : null}
      onSquare={() => go.swap({ name: "receive" })}
      onBack={go.back}
    />
  );
}

function ShelfPage(props: { readonly parcelIds: readonly string[] }) {
  const { desk, go } = useShop();
  const { shelfNames } = useCounter();
  const saving = useSaving(go.back);
  if (saving.page) return saving.page;
  return (
    <PutOnShelf
      parcels={props.parcelIds.map((parcelId) => ({
        parcelId,
        number: desk.numberOf(parcelId),
      }))}
      names={shelfNames}
      onSave={(shelf) =>
        saving.save(async () => {
          await desk.shelve(props.parcelIds, shelf);
          go.home();
        })
      }
      onLater={go.home}
    />
  );
}

function LostPage(props: { readonly parcelId: string }) {
  const { parcelId } = props;
  const { desk, go } = useShop();
  const [state, setState] = useState<LostState>({ kind: "LOOK" });
  const [shelf] = useState(() => desk.shelfOf(parcelId));
  const saving = useSaving(go.back);
  if (saving.page) return saving.page;
  return (
    <CannotFind
      state={state}
      shelf={shelf}
      number={desk.numberOf(parcelId)}
      onStill={() =>
        saving.save(async () => {
          const reference = await desk.sayNotFound(parcelId);
          await desk.endHold(parcelId);
          setState(reference === null ? { kind: "KEPT" } : { kind: "TOLD", reference });
        })
      }
      onFound={() =>
        saving.save(async () => {
          await desk.sayFound(parcelId);
          go.swap({ name: "parcel", parcelId });
        })
      }
      onBack={go.home}
    />
  );
}

function ReceivePage(props: { readonly ticket?: string }) {
  const { desk, go } = useShop();
  const { t } = useText();
  const { shelfNames } = useCounter();
  const [shelf, setShelf] = useState<string | null>(null);
  const saving = useSaving(go.home);
  if (saving.page) return saving.page;
  return (
    <TakeOver
      side="SHOP"
      myName={desk.place.name}
      {...(props.ticket === undefined ? {} : { ticket: props.ticket })}
      goesElsewhere={(parcelId) => {
        const goesTo = desk.parcel(parcelId)?.detail?.goesTo ?? null;
        return goesTo === null ? null : placeWords(t, goesTo);
      }}
      then={(parcels) => ({
        body: <ShelfPicker names={shelfNames} value={shelf} onChange={setShelf} />,
        footer: (
          <>
            <Button
              icon="tick"
              label={t(parcels.length === 1 ? "shelf.savedOne" : "shelf.saved")}
              isDisabled={!shelf}
              onPress={() =>
                saving.save(async () => {
                  const ids = parcels.map(({ parcelId }) => parcelId);
                  await desk.shelve(ids, shelf ?? "");
                  go.home();
                })
              }
            />
            <Button kind="link" label={t("shelf.later")} onPress={go.home} />
          </>
        ),
      })}
    />
  );
}

function ToRiderPage(props: { readonly parcelIds?: readonly string[] }) {
  const { desk } = useShop();
  const { t } = useText();
  const view = useCounter();
  const leaving = view.leaving?.state === "OK" ? view.leaving.value : null;
  const leaves = new Set(leaving?.flatMap(({ parcelIds }) => parcelIds));
  const parcels = view.here
    .filter(({ number, isKept }) => number !== null && !isKept)
    .map(({ parcelId, number, shelf }) => ({
      parcelId,
      trackingNumber: number ?? "",
      line: `${t("shelf.word")} ${shelfWords(shelf, t)}`,
    }))
    .sort((a, b) => Number(leaves.has(b.parcelId)) - Number(leaves.has(a.parcelId)));
  return (
    <PassOn
      side="SHOP"
      myName={desk.place.name}
      parcels={parcels}
      {...(props.parcelIds === undefined ? {} : { start: props.parcelIds })}
      isAwaited={(parcelId) => !leaves.has(parcelId) && desk.isAwaited(parcelId)}
    />
  );
}

/** By shelf, as someone walks along them with a pen. */
function CopyPage() {
  const { go } = useShop();
  const { t } = useText();
  const { here } = useCounter();
  const names = [...new Set(here.map(({ shelf }) => shelf))].sort();
  return (
    <ListToCopy
      groups={names.map((name) => ({
        name: shelfWords(name, t),
        numbers: here.flatMap(({ shelf, number }) => (shelf === name && number ? [number] : [])),
      }))}
      onBack={go.back}
    />
  );
}

function RidersPage() {
  const { desk, go } = useShop();
  const { leaving } = useCounter();
  return (
    <RidersToday
      leaving={leaving}
      onArrives={() => go.open({ name: "receive" })}
      onTakes={(parcelIds) => go.open({ name: "toRider", parcelIds })}
      onRetry={() => desk.wake()}
    />
  );
}

function HoldsPage() {
  const { desk, go } = useShop();
  const { holds } = useCounter();
  return (
    <OnHold
      holds={holds.map((hold) => {
        const parcel = desk.parcel(hold.parcelId);
        return {
          ...hold,
          number: desk.numberOf(hold.parcelId),
          person: parcel?.detail?.person ?? null,
          shelf: desk.shelfOf(hold.parcelId),
        };
      })}
      onOpen={(parcelId) => go.open({ name: "handOut", parcelId })}
      onEnd={(parcelId) => desk.endHold(parcelId)}
      onNew={() => go.swap({ name: "find" })}
      onBack={go.back}
    />
  );
}

function HoursPage() {
  const { desk, go } = useShop();
  const { place } = useCounter();
  return <ShopHours place={place} onRetry={() => desk.wake()} onBack={go.back} />;
}

function MorePage() {
  const { desk, go } = useShop();
  return (
    <ShopMore
      name={desk.place.name}
      onOpen={(item) => {
        const routes = {
          duty: { name: "duty" },
          holds: { name: "holds" },
          fromSeller: { name: "fromSeller" },
          hours: { name: "hours" },
          record: { name: "myRecord" },
          whatWeRecord: { name: "what" },
          settings: { name: "settings" },
          paper: { name: "paper" },
        } as const satisfies Record<typeof item, ShopRoute>;
        go.open(routes[item]);
      }}
    />
  );
}

function LeavePage() {
  const { desk, go } = useShop();
  const { duty } = useCounter();
  return (
    <LeavePhone
      name={duty?.kind === "SERVING" ? duty.person.name : null}
      onLeave={async () => {
        await desk.leavePhone();
        go.home();
      }}
      onBack={go.back}
    />
  );
}

const heldOf = ({ custody, number, detail, shelf }: ShopParcel): readonly Held[] =>
  custody === null
    ? []
    : [
        {
          custody,
          delivery: { person: detail?.person ?? null, place: shelf, directions: null, number },
          size: null,
          dueAtMs: null,
          paysSeller: false,
        },
      ];

function HelpPage(props: Pick<Extract<ShopRoute, { name: "help" }>, "kind">) {
  const { phone, go } = useShop();
  const { here } = useCounter();
  const { kind } = props;
  const alarm = kind === "ROBBED" ? kind : null;
  const told = useAlarm(alarm);
  return (
    <Help
      told={alarm === null ? null : told}
      kind={kind}
      kinds={["ROBBED", "POLICE", "WANTS_PARCEL", "ILL"]}
      held={here.flatMap(heldOf)}
      onKind={(next) => go.open({ name: "help", kind: next })}
      on999={() => void phone.open.dialler("999")}
      onBack={go.back}
    />
  );
}

export function ShopBattery(props: { readonly percent: number; readonly onWritten: () => void }) {
  const { desk } = useShop();
  const { here } = useCounter();
  const { pendingCount } = useStatus();
  const isOnline = useOnline();
  return (
    <BatteryLow
      percent={props.percent}
      held={here.flatMap(heldOf)}
      waiting={pendingCount}
      isOnline={isOnline}
      onSend={() => desk.wake()}
      onWritten={props.onWritten}
    />
  );
}
