import { useCallback, useEffect, useState } from "react";

import { useText } from "../../i18n/translate";
import type { Route } from "../../navigation/stack";
import {
  BatteryLow,
  Holding,
  type Held,
  type MissingState,
  MissingParcel,
  Today,
} from "../../screens/home";
import {
  CallHidden,
  GiveJobBack,
  JobDetail,
  JobList,
  NotAvailable,
  type OfferState,
  OneOffer,
} from "../../screens/jobs";
import { DayEnded, EndDay, Help, More, MyShift, SignOut } from "../../screens/me";
import { KnownParcel, NotMine } from "../../screens/scan";
import { MyVisits, OneVisit } from "../../screens/visits";
import { MOST_VISITS } from "../../server/riderServer";
import type { Offer } from "../../work/ports";
import { useAlarm } from "../../app/useAlarm";
import { useApp, useDesk, useFeel, useOnline, useStatus, useStop } from "../useApp";
import {
  ClockPage,
  MyRecordPage,
  NoticesPage,
  OneRecordPage,
  RecordsPage,
  SettingsPage,
  usePositionUse,
  useSaving,
  WhatPage,
} from "../../app/flows/CommonPages";
import { Scan } from "../../app/flows/Scan";
import { Changes } from "../../app/flows/Changes";
import { PassOn } from "../../app/flows/PassOn";
import { Loading } from "../../app/flows/Small";
import { UnlessItStays } from "../../app/flows/Stays";
import { offerIn, TakeOver } from "../../app/flows/TakeOver";
import { DeadPhone, ListToCopy } from "../../screens/paper";
import { Button } from "../../ui/basics";
import { Collect } from "./Collect";
import { CouldNot } from "./CouldNot";
import { Deliver } from "./Deliver";
import { AllTrips, HubPage, LoadTripPage, NotStarted, TodaysTrips, TripPage } from "./Trips";
import type { Day } from "../trips";
import { isBack } from "../../work/parcelBook";

const HOUR = 3_600_000;
const STALE_MS = 12 * HOUR;
const LONG_PAST_MS = HOUR;

export function Page(props: { readonly route: Route }) {
  const { route } = props;
  const { go, desk, clock } = useApp();
  const leaveStop = useCallback(
    (parcelId: string) => desk.visits.leave(parcelId, clock.nowMs()).then(() => desk.refresh()),
    [desk, clock],
  );
  switch (route.name) {
    case "today":
      return <TodayPage />;
    case "holding":
      return <HoldingPage />;
    case "jobs":
      return <JobsPage />;
    case "more":
      return <MorePage />;
    case "scan":
      return <ScanPage />;
    case "parcel":
      return (
        <UnlessItStays parcelId={route.parcelId}>
          <ParcelPage {...route} />
        </UnlessItStays>
      );
    case "deliver":
      return (
        <UnlessItStays parcelId={route.parcelId} onStop={leaveStop}>
          <Deliver {...route} />
        </UnlessItStays>
      );
    case "collect":
      return route.purpose === "RETURN" && route.parcelId !== null ? (
        <UnlessItStays parcelId={route.parcelId}>
          <Collect {...route} />
        </UnlessItStays>
      ) : (
        <Collect {...route} />
      );
    case "couldNot":
      return <CouldNot parcelId={route.parcelId} start={route.start} />;
    case "job":
      return <JobPage jobId={route.jobId} />;
    case "offer":
      return <OfferPage offerId={route.offerId} />;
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
      return <SignOutPage />;
    case "shift":
      return <ShiftPage />;
    case "endDay":
      return <EndDayPage />;
    case "what":
      return <WhatPage isFirstTime={false} />;
    case "missing":
      return <MissingPage />;
    case "handIn":
      return <HandInPage {...route} />;
    case "visits":
      return <VisitsPage />;
    case "visit":
      return <VisitPage key={route.id} id={route.id} />;
    case "trip":
      return <TripPage tripId={route.tripId} />;
    case "hub":
      return <HubPage />;
    case "loadTrip":
      return <LoadTripPage {...route} />;
    case "takeFrom":
      return <TakePage {...route} />;
    case "help":
      return <HelpPage kind={route.kind} />;
    case "paper":
      return (
        <DeadPhone side="RIDER" onCopy={() => go.open({ name: "copyList" })} onBack={go.back} />
      );
    case "copyList":
      return <CopyPage />;
    case "soon":
      return <SoonPage title={route.title} />;
  }
}

function useIsLongPastEnd(): boolean {
  const { shift, time } = useDesk();
  const { clock } = useApp();
  const end = shift?.state === "OK" ? shift.value.plannedEndMs : null;
  return time.startedAtMs !== null && end !== null && clock.nowMs() > end + LONG_PAST_MS;
}

function useRefused() {
  const { go } = useApp();
  return (held: Held) => {
    const sequence = held.custody.release?.sequence ?? held.custody.takeSequence;
    go.open({ name: "record", sequence });
  };
}

/** With trips, the next stop is one of the trip that is ridden, and not one still at the hub. */
function nextStopOf(day: Day | null): string | null | undefined {
  if (day === null) return undefined;
  return day.current?.stops.find(({ state }) => state === "OPEN")?.jobId ?? null;
}

function TodayPage() {
  const { desk, go, clock } = useApp();
  const view = useDesk();
  const { lastSync, pendingCount, deviceStatus } = useStatus();
  const isOnline = useOnline();
  const askStillWorking = useIsLongPastEnd();
  const onRefused = useRefused();
  const visit = view.visits[0] ?? null;
  const atVisit =
    visit === null ? null : view.held.find((one) => one.custody.parcelId === visit.parcelId);
  return (
    <Today
      name={desk.rider.name}
      worksFor={desk.rider.worksFor}
      held={view.isRead ? view.held : null}
      unconfirmed={view.unconfirmed.length}
      changes={<Changes onParcel={(parcelId) => go.open({ name: "parcel", parcelId })} />}
      refused={view.refused}
      openVisit={atVisit?.delivery ?? null}
      notSentInList={pendingCount}
      work={view.work}
      trips={<TodaysTrips />}
      nextJobId={nextStopOf(view.day)}
      shift={view.shift}
      isOnline={isOnline}
      isStale={lastSync !== null && pendingCount > 0 && clock.nowMs() - lastSync.atMs > STALE_MS}
      isPaused={deviceStatus === "SUSPENDED"}
      askStillWorking={askStillWorking}
      onScan={() => go.open({ name: "scan" })}
      onHolding={() => go.open({ name: "holding" })}
      onRefused={onRefused}
      onJob={({ id }) => go.open({ name: "job", jobId: id })}
      onJobs={() => go.open({ name: "jobs" })}
      onVisit={() => visit && go.open({ name: "deliver", parcelId: visit.parcelId })}
      onShift={() => go.open({ name: "shift" })}
      onSend={() => desk.wake()}
      onRetry={() => desk.wake()}
    />
  );
}

function HoldingPage() {
  const { go } = useApp();
  const view = useDesk();
  const isOnline = useOnline();
  const onRefused = useRefused();
  if (!view.isRead) return <LoadingPage />;
  return (
    <Holding
      held={view.held}
      mustStay={view.mustStay}
      unconfirmed={view.unconfirmed}
      isOnline={isOnline}
      onOpen={({ custody }) => go.open({ name: "parcel", parcelId: custody.parcelId })}
      onRefused={onRefused}
      onStillHere={({ custody }) => go.open({ name: "deliver", parcelId: custody.parcelId })}
      onScan={() => go.open({ name: "scan" })}
      onMissing={() => go.open({ name: "missing" })}
      onHandIn={() => go.open({ name: "handIn" })}
      onTake={() => go.open({ name: "takeFrom" })}
    />
  );
}

function LoadingPage() {
  const { t } = useText();
  return <Loading title={t("tab.holding")} />;
}

function JobsPage() {
  const { desk, go } = useApp();
  const { work } = useDesk();
  return (
    <JobList
      work={work}
      trips={<AllTrips />}
      onOpen={({ id }) => go.open({ name: "job", jobId: id })}
      onOffer={({ id }) => go.open({ name: "offer", offerId: id })}
      onRetry={() => desk.wake()}
    />
  );
}

function JobPage(props: { readonly jobId: string }) {
  const { desk, phone, go, supportNumber } = useApp();
  const { t } = useText();
  const { work, held } = useDesk();
  const isOnline = useOnline();
  const [page, setPage] = useState<"JOB" | "CALL" | "GIVE_BACK" | "CANNOT">("JOB");
  const [number, setNumber] = useState<string | null>(null);
  const job =
    work?.state === "OK" ? work.value.jobs.find(({ id }) => id === props.jobId) : undefined;
  if (job === undefined || work?.state !== "OK") {
    return <NotAvailable title={t("tab.jobs")} line={t("job.gone")} onBack={go.back} />;
  }
  const mine = job.parcels.find(({ parcelId }) =>
    held.some(({ custody }) => custody.parcelId === parcelId),
  );
  const start = () => {
    if (job.kind === "COLLECT") {
      return go.open({ name: "collect", jobId: job.id, parcelId: null, purpose: "COLLECT" });
    }
    if (mine === undefined) return go.open({ name: "scan" });
    return go.open({ name: "deliver", parcelId: mine.parcelId });
  };
  if (page === "CALL") {
    return (
      <CallHidden
        name={job.person}
        number={number === null ? "SUPPORT" : "HIDDEN"}
        onCall={() => {
          const target = number ?? supportNumber;
          return target === null ? undefined : phone.open.dialler(target);
        }}
        onBack={() => setPage("JOB")}
      />
    );
  }
  if (page === "CANNOT") {
    return (
      <NotAvailable
        title={t("giveBack.title")}
        line={t("giveBack.missing")}
        onBack={() => setPage("JOB")}
      />
    );
  }
  if (page === "GIVE_BACK") {
    return (
      <GiveJobBack
        holdsParcel={mine !== undefined}
        onBack={() => setPage("JOB")}
        onGiveBack={async (reason) => {
          const answer = await desk.server.jobs.giveBack(job.id, reason, desk.newKey());
          if (answer.state !== "OK") return setPage("CANNOT");
          await desk.wake();
          go.home();
        }}
      />
    );
  }
  return (
    <JobDetail
      job={job}
      asOfMs={work.asOfMs}
      isOnline={isOnline}
      isStillHere={mine !== undefined}
      onMap={() => phone.open.map(job.place)}
      onCall={async () => {
        const answer = await desk.server.calls.numberFor(job.id);
        setNumber(answer.state === "OK" ? answer.value : null);
        setPage("CALL");
      }}
      onArrived={start}
      onTheyAreHere={start}
      onGiveBack={() => setPage("GIVE_BACK")}
      onBack={go.back}
    />
  );
}

function OfferPage(props: { readonly offerId: string }) {
  const { desk, clock, go } = useApp();
  const { work } = useDesk();
  const { t } = useText();
  const found =
    work?.state === "OK" ? work.value.offers.find(({ id }) => id === props.offerId) : undefined;
  const [offer] = useState<Offer | undefined>(found);
  const [key] = useState(() => desk.newKey());
  const [state, setState] = useState<OfferState>("OPEN");
  if (offer === undefined) {
    return <NotAvailable title={t("offer.title")} line={t("job.gone")} onBack={go.back} />;
  }
  const isLate = state === "OPEN" && clock.nowMs() > offer.answerByMs;
  return (
    <OneOffer
      offer={offer}
      state={isLate ? "TOO_LATE" : state}
      seenAtMs={work?.state === "OK" ? work.asOfMs : clock.nowMs()}
      onTake={async () => {
        const answer = await desk.server.jobs.accept(offer.id, key);
        if (answer.state === "OK") {
          setState(answer.value);
          await desk.wake();
        } else setState(answer.state === "NO_NETWORK" ? "NO_NETWORK" : "UNKNOWN");
      }}
      onDecline={async () => {
        await desk.server.jobs.decline(offer.id, desk.newKey());
        await desk.wake();
        go.back();
      }}
      onJob={() => go.swap({ name: "job", jobId: offer.job.id })}
      onBack={go.back}
    />
  );
}

function MorePage() {
  const { desk, go } = useApp();
  const { time } = useDesk();
  return (
    <More
      name={desk.rider.name}
      worksFor={desk.rider.worksFor}
      shiftSince={time.startedAtMs}
      onOpen={(item) => {
        const routes = {
          shift: { name: "shift" },
          visits: { name: "visits" },
          record: { name: "myRecord" },
          whatWeRecord: { name: "what" },
          settings: { name: "settings" },
          earnings: { name: "soon", title: "more.earnings" },
          vehicle: { name: "soon", title: "more.vehicle" },
          papers: { name: "soon", title: "more.papers" },
          paper: { name: "paper" },
        } as const satisfies Record<typeof item, Route>;
        go.open(routes[item]);
      }}
    />
  );
}

function VisitsPage() {
  const { desk, go } = useApp();
  const { keptVisits } = useDesk();
  const { pendingCount } = useStatus();
  useEffect(() => void desk.readVisits(), [desk, pendingCount]);
  return (
    <MyVisits
      visits={keptVisits}
      most={MOST_VISITS}
      waiting={pendingCount}
      numberOf={(parcelId) => desk.numberOf(parcelId)}
      onOpen={({ id }) => go.open({ name: "visit", id })}
      onRetry={() => desk.readVisits()}
      onBack={go.back}
    />
  );
}

function VisitPage(props: { readonly id: string }) {
  const { desk, go } = useApp();
  const { t } = useText();
  const { keptVisits, visitTerms } = useDesk();
  const list = keptVisits?.state === "OK" ? keptVisits.value : [];
  const visit = list.find(({ id }) => id === props.id);
  if (visit === undefined) {
    return <NotAvailable title={t("visit.title")} line={t("visit.gone")} onBack={go.back} />;
  }
  const counted = list.find(({ id }) => id === visit.paidWith);
  return (
    <OneVisit
      visit={visit}
      number={desk.numberOf(visit.parcelId)}
      terms={visitTerms}
      onCounted={counted === undefined ? null : () => go.swap({ name: "visit", id: counted.id })}
      onBack={go.back}
    />
  );
}

function SoonPage(props: { readonly title: Extract<Route, { name: "soon" }>["title"] }) {
  const { go } = useApp();
  const { t } = useText();
  return <NotAvailable title={t(props.title)} line={t("more.missing")} onBack={go.back} />;
}

function CopyPage() {
  const { go } = useApp();
  const { t } = useText();
  const { held } = useDesk();
  const numbers = held.flatMap(({ delivery }) => (delivery.number ? [delivery.number] : []));
  return (
    <ListToCopy
      groups={numbers.length === 0 ? [] : [{ name: t("today.withYou"), numbers }]}
      onBack={go.back}
    />
  );
}

/** Gives what the rider holds to a shop or a hub. */
function HandInPage(props: { readonly parcelIds?: readonly string[] }) {
  const { desk } = useApp();
  const { held } = useDesk();
  const parcels = held.flatMap(({ custody, delivery }) =>
    delivery.number === null
      ? []
      : [
          {
            parcelId: custody.parcelId,
            trackingNumber: delivery.number,
            line: delivery.person,
          },
        ],
  );
  const start = props.parcelIds === undefined ? {} : { start: props.parcelIds };
  return <PassOn side="RIDER" myName={desk.rider.name} parcels={parcels} {...start} />;
}

function TakePage(props: { readonly ticket?: string }) {
  const { desk, go } = useApp();
  const { t } = useText();
  return (
    <TakeOver
      side="RIDER"
      myName={desk.rider.name}
      {...(props.ticket === undefined ? {} : { ticket: props.ticket })}
      then={() => ({ footer: <Button label={t("done")} onPress={go.home} /> })}
    />
  );
}

/** A scan from Today: the parcel decides what comes next. */
function ScanPage() {
  const { desk, phone, go } = useApp();
  const { t } = useText();
  const feel = useFeel();
  const [unknown, setUnknown] = useState<string | null>(null);
  const [isInHand, setInHand] = useState<boolean | null>(null);
  const { held } = useDesk();
  const isAtSeller = (parcelId: string) =>
    desk.grantFor(parcelId, "COLLECT") !== null &&
    !held.some(({ custody }) => custody.parcelId === parcelId);
  if (unknown !== null) {
    return (
      <NotMine
        number={unknown}
        isInHand={isInHand}
        onInHand={(isHere) => (isHere ? setInHand(true) : go.back())}
        onDone={go.home}
        onBack={() => setUnknown(null)}
      />
    );
  }
  return (
    <Scan
      title={t("scan.title")}
      onBack={go.back}
      onText={(ticket) => {
        if (offerIn(ticket, "RIDER", desk.me.id) === null) return false;
        go.swap({ name: "takeFrom", ticket });
        return true;
      }}
      onNumber={(number) => {
        const parcelId = desk.parcelIdOf(number);
        feel(parcelId === null ? "WRONG" : "RIGHT");
        if (parcelId === null) setUnknown(number);
        else if (isAtSeller(parcelId)) {
          go.swap({ name: "collect", jobId: null, parcelId, purpose: "COLLECT" });
        } else go.swap({ name: "parcel", parcelId, scannedAt: phone.elapsedMs() });
      }}
    />
  );
}

function ParcelPage(props: { readonly parcelId: string; readonly scannedAt?: number }) {
  const { parcelId, scannedAt } = props;
  const { desk, go } = useApp();
  const when = useWhenOf();
  const view = useDesk();
  const held = view.held.find(({ custody }) => custody.parcelId === parcelId);
  const returns = desk.grantFor(parcelId, "RETURN") !== null;
  const state =
    held !== undefined
      ? isBack(held.custody)
        ? "CAME_BACK"
        : returns
          ? "TO_RETURN"
          : "WITH_ME"
      : desk.grantFor(parcelId, "COLLECT") !== null
        ? "TO_COLLECT"
        : [...view.toGive, ...view.unconfirmed].some(({ custody }) => custody.parcelId === parcelId)
          ? "GIVEN"
          : null;
  const { t } = useText();
  useStop(state === "WITH_ME");
  if (state === null) {
    return <NotAvailable title={t("parcel.number")} line={t("notMine.line")} onBack={go.back} />;
  }
  return (
    <KnownParcel
      delivery={
        held?.delivery ?? {
          person: null,
          place: null,
          directions: null,
          number: desk.numberOf(parcelId),
        }
      }
      state={state}
      since={held === undefined ? null : when(held.custody.takenAtMs)}
      onMain={() => {
        if (state === "WITH_ME") {
          return go.swap({
            name: "deliver",
            parcelId,
            ...(scannedAt === undefined ? {} : { scannedAt }),
          });
        }
        if (state === "CAME_BACK") return go.swap({ name: "handIn", parcelIds: [parcelId] });
        const purpose = state === "TO_RETURN" ? "RETURN" : "COLLECT";
        return go.swap({ name: "collect", jobId: null, parcelId, purpose });
      }}
      onCouldNot={() => go.swap({ name: "couldNot", parcelId, start: "ASK" })}
      onBack={go.back}
    />
  );
}

function useWhenOf() {
  const { times } = useText();
  const { clock } = useApp();
  return (ms: number) => times.said(ms, clock.nowMs());
}

function SignOutPage() {
  const { desk, signOut, go } = useApp();
  const { pendingCount } = useStatus();
  const { held, unconfirmed } = useDesk();
  return (
    <SignOut
      waiting={pendingCount}
      held={held.length + unconfirmed.length}
      onSend={() => desk.wake()}
      onSignOut={signOut}
      onStay={go.back}
    />
  );
}

function ShiftPage() {
  const { desk, clock, go } = useApp();
  const view = useDesk();
  const { time, shift, held } = view;
  const isLongPastEnd = useIsLongPastEnd();
  const [position] = usePositionUse();
  const saving = useSaving(go.back);
  const tell = (step: "START" | "BREAK" | "RESUME") =>
    void desk.server.shift.step(step, desk.newKey()).catch(() => undefined);
  if (saving.page) return saving.page;
  return (
    <MyShift
      time={time}
      server={shift}
      held={held.length}
      position={position}
      isLongPastEnd={isLongPastEnd}
      onStart={() =>
        saving.save(async () => {
          await desk.keepTime({ startedAtMs: clock.nowMs(), breakSinceMs: null });
          tell("START");
          void desk.heartbeat(desk.newKey()).catch(() => undefined);
        })
      }
      onBreak={() =>
        saving.save(async () => {
          await desk.keepTime({ ...time, breakSinceMs: clock.nowMs() });
          tell("BREAK");
        })
      }
      onResume={() =>
        saving.save(async () => {
          await desk.keepTime({ ...time, breakSinceMs: null });
          tell("RESUME");
        })
      }
      onEnd={() => go.open({ name: "endDay" })}
      onHolding={() => go.open({ name: "holding" })}
      onPosition={() => go.open({ name: "what" })}
      onRetry={() => desk.wake()}
      onBack={go.back}
    />
  );
}

function EndDayPage() {
  const { desk, clock, go } = useApp();
  const { held, unconfirmed, time } = useDesk();
  const { pendingCount } = useStatus();
  const [ended, setEnded] = useState<{ readonly atMs: number; readonly workedMs: number } | null>(
    null,
  );
  const saving = useSaving(go.back);
  if (ended !== null) {
    return (
      <DayEnded
        {...ended}
        held={held.length}
        unconfirmed={unconfirmed.length}
        waiting={pendingCount}
        onDone={go.home}
      />
    );
  }
  if (saving.page) return saving.page;
  return (
    <EndDay
      held={held}
      unconfirmed={unconfirmed}
      waiting={pendingCount}
      trips={<NotStarted />}
      onHandIn={() => go.open({ name: "handIn" })}
      onBack={go.back}
      onEnd={() =>
        saving.save(async () => {
          const atMs = clock.nowMs();
          const workedMs = Math.max(0, atMs - (time.startedAtMs ?? atMs));
          await desk.keepTime({ startedAtMs: null, breakSinceMs: null });
          void desk.server.shift.step("END", desk.newKey()).catch(() => undefined);
          setEnded({ atMs, workedMs });
          void desk.wake();
        })
      }
    />
  );
}

function MissingPage() {
  const { desk, go } = useApp();
  const { held } = useDesk();
  const [state, setState] = useState<MissingState>({ kind: "ASK" });
  const [key] = useState(() => desk.newKey());
  return (
    <MissingParcel
      held={held}
      state={state}
      onBack={go.back}
      onTell={async ({ custody }, lastSeen) => {
        const answer = await desk.server.tell.missing(custody.parcelId, lastSeen, key);
        setState(
          answer.state === "OK"
            ? { kind: "TOLD", reference: answer.value }
            : { kind: answer.state === "NOT_AVAILABLE" ? "NOT_AVAILABLE" : "NO_ANSWER" },
        );
      }}
    />
  );
}

function HelpPage(props: { readonly kind: Extract<Route, { name: "help" }>["kind"] }) {
  const { phone, go } = useApp();
  const { held } = useDesk();
  const { kind } = props;
  const alarm = kind === "ROBBED" || kind === "ACCIDENT" ? kind : null;
  const told = useAlarm(alarm);
  return (
    <Help
      told={alarm === null ? null : told}
      kind={props.kind}
      held={held}
      onKind={(kind) => go.open({ name: "help", kind })}
      on999={() => void phone.open.dialler("999")}
      onBack={go.back}
    />
  );
}

export function BatteryPage(props: { readonly percent: number; readonly onWritten: () => void }) {
  const { desk } = useApp();
  const { held } = useDesk();
  const { pendingCount } = useStatus();
  const isOnline = useOnline();
  return (
    <BatteryLow
      percent={props.percent}
      held={held}
      waiting={pendingCount}
      isOnline={isOnline}
      onSend={() => desk.wake()}
      onWritten={props.onWritten}
    />
  );
}
