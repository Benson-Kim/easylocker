import { useEffect, useMemo, useState } from "react";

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
import {
  DayEnded,
  EndDay,
  Help,
  More,
  MyShift,
  type NoticePage,
  Notices,
  type PositionUse,
  Settings,
  SignOut,
  WhatWeRecord,
} from "../../screens/me";
import {
  MyRecord,
  MySide,
  OneRecord,
  Records,
  type ShownRecord,
  WrongClock,
} from "../../screens/records";
import { KnownParcel, NotMine } from "../../screens/scan";
import type { Offer } from "../../work/ports";
import { type NoticeRead, NOTICE_VERSION } from "../preferences";
import { useApp, useDesk, useFeel, useOnline, useStatus } from "../useApp";
import { Collect } from "./Collect";
import { CouldNot } from "./CouldNot";
import { Deliver } from "./Deliver";
import { Loading, NotSaved } from "./Small";
import { Scan } from "./Scan";

const HOUR = 3_600_000;
const STALE_MS = 12 * HOUR;
const LONG_PAST_MS = HOUR;

export function Page(props: { readonly route: Route }) {
  const { route } = props;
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
      return <ParcelPage {...route} />;
    case "deliver":
      return <Deliver {...route} />;
    case "collect":
      return <Collect {...route} />;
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
      return <NoticesPage />;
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
    case "help":
      return <HelpPage kind={route.kind} />;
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
      refused={view.refused}
      openVisit={atVisit?.delivery ?? null}
      notSentInList={pendingCount}
      work={view.work}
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
      unconfirmed={view.unconfirmed}
      isOnline={isOnline}
      onOpen={({ custody }) => go.open({ name: "parcel", parcelId: custody.parcelId })}
      onRefused={onRefused}
      onStillHere={({ custody }) => go.open({ name: "deliver", parcelId: custody.parcelId })}
      onScan={() => go.open({ name: "scan" })}
      onMissing={() => go.open({ name: "missing" })}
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
          record: { name: "myRecord" },
          whatWeRecord: { name: "what" },
          settings: { name: "settings" },
          earnings: { name: "soon", title: "more.earnings" },
          vehicle: { name: "soon", title: "more.vehicle" },
          papers: { name: "soon", title: "more.papers" },
          paper: { name: "soon", title: "more.paper" },
        } as const satisfies Record<typeof item, Route>;
        go.open(routes[item]);
      }}
    />
  );
}

function SoonPage(props: { readonly title: Extract<Route, { name: "soon" }>["title"] }) {
  const { go } = useApp();
  const { t } = useText();
  return (
    <NotAvailable
      title={t(props.title)}
      line={t(props.title === "end.handIn" ? "end.handIn.missing" : "more.missing")}
      onBack={go.back}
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
      ? returns
        ? "TO_RETURN"
        : "WITH_ME"
      : desk.grantFor(parcelId, "COLLECT") !== null
        ? "TO_COLLECT"
        : [...view.toGive, ...view.unconfirmed].some(({ custody }) => custody.parcelId === parcelId)
          ? "GIVEN"
          : null;
  const { t } = useText();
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

/** Runs what a press stores. When the phone cannot, the page says so and the same press works later. */
function useSaving(onBack: () => void) {
  const [failed, setFailed] = useState<{ error: unknown; again: () => Promise<void> } | null>(null);
  const save = async (action: () => Promise<void>): Promise<void> => {
    try {
      await action();
      setFailed(null);
    } catch (error) {
      setFailed({ error, again: () => save(action) });
    }
  };
  const page = failed && (
    <NotSaved
      error={failed.error}
      onAgain={failed.again}
      onBack={() => (setFailed(null), onBack())}
    />
  );
  return { page, save };
}

const PAGE = 30;

function useLines(limit: number) {
  const { desk } = useApp();
  const view = useDesk();
  const status = useStatus();
  const [found, setFound] = useState<{ lines: readonly ShownRecord[]; hasOlder: boolean } | null>(
    null,
  );
  useEffect(() => {
    let isHere = true;
    void desk
      .lines(limit)
      .then((lines) => isHere && setFound(lines))
      .catch(() => isHere && setFound({ lines: [], hasOlder: false }));
    return () => {
      isHere = false;
    };
  }, [desk, limit, view, status]);
  return found;
}

function RecordsPage() {
  const { desk, go } = useApp();
  const { handIn } = useDesk();
  const status = useStatus();
  const isOnline = useOnline();
  const found = useLines(PAGE);
  const waiting = (found?.lines ?? []).filter(({ state }) => state === "WAITING").reverse();
  return (
    <Records
      status={status}
      isOnline={isOnline}
      waiting={waiting}
      handIn={handIn}
      onSend={() => desk.wake()}
      onRecord={() => go.open({ name: "myRecord" })}
      onClock={() => go.open({ name: "clock" })}
      onBack={go.back}
    />
  );
}

function ClockPage() {
  const { phone, desk, go } = useApp();
  const { clockOffsetMs } = useStatus();
  const isRight = clockOffsetMs === null;
  useEffect(() => {
    if (isRight) go.back();
  }, [isRight, go]);
  useEffect(() => phone.onFront(() => void desk.wake()), [phone, desk]);
  return (
    <WrongClock
      offsetMs={clockOffsetMs ?? 0}
      onSettings={() => phone.open.clockSettings()}
      onGoOn={go.home}
      onBack={go.back}
    />
  );
}

function MyRecordPage() {
  const { go } = useApp();
  const { lastSync } = useStatus();
  const [limit, setLimit] = useState(PAGE);
  const found = useLines(limit);
  const { t } = useText();
  if (found === null) return <Loading title={t("record.title")} />;
  return (
    <MyRecord
      lines={found.lines}
      hasOlder={found.hasOlder}
      asOfMs={lastSync?.outcome === "IN_SYNC" ? lastSync.atMs : null}
      onOpen={({ event }) => go.open({ name: "record", sequence: event.sequence })}
      onOlder={() => setLimit(limit + PAGE)}
      onBack={go.back}
    />
  );
}

const EVERY = 2_000;

function OneRecordPage(props: { readonly sequence: number }) {
  const { desk, go } = useApp();
  const { t } = useText();
  const found = useLines(EVERY);
  const [isTelling, setTelling] = useState(false);
  const [told, setTold] = useState<"ASK" | "SENT" | "NOT_AVAILABLE" | "NO_ANSWER">("ASK");
  const [key] = useState(() => desk.newKey());
  const line = found?.lines.find(({ event }) => event.sequence === props.sequence);
  if (line === undefined) {
    return found === null ? (
      <Loading title={t("record.title")} />
    ) : (
      <NotAvailable title={t("record.title")} line={t("record.tooOld")} onBack={go.back} />
    );
  }
  if (isTelling) {
    return (
      <MySide
        state={told}
        onBack={() => setTelling(false)}
        onSend={async (what, words) => {
          const { state } = await desk.server.tell.mySide(props.sequence, what, words, key);
          setTold(
            state === "OK" ? "SENT" : state === "NOT_AVAILABLE" ? "NOT_AVAILABLE" : "NO_ANSWER",
          );
        }}
      />
    );
  }
  return (
    <OneRecord
      line={line}
      onSide={() => setTelling(true)}
      onClock={() => go.open({ name: "clock" })}
      onBack={go.back}
    />
  );
}

function NoticesPage() {
  const { desk, go } = useApp();
  const [notices, setNotices] = useState<Awaited<
    ReturnType<typeof desk.server.notices.list>
  > | null>(null);
  const load = useMemo(() => async () => setNotices(await desk.server.notices.list()), [desk]);
  useEffect(() => void load(), [load]);
  return (
    <Notices
      notices={notices}
      onOpen={({ parcelId }) =>
        parcelId === null ? undefined : go.open({ name: "parcel", parcelId })
      }
      onRetry={load}
      onBack={go.back}
    />
  );
}

function SettingsPage() {
  const { preferences, changePreferences, version, go } = useApp();
  return (
    <Settings
      preferences={preferences}
      version={version}
      onChange={changePreferences}
      onWhatWeRecord={() => go.open({ name: "what" })}
      onSignOut={() => go.open({ name: "signOut" })}
      onBack={go.back}
    />
  );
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

export function usePositionUse(): readonly [PositionUse, () => Promise<void>] {
  const { phone } = useApp();
  const [use, setUse] = useState<PositionUse>("OFF");
  const read = useMemo(
    () => async () => {
      const permission = await phone.position.permission();
      setUse(permission === "ALLOWED" ? "ON" : permission === "BLOCKED" ? "REFUSED" : "OFF");
    },
    [phone],
  );
  useEffect(() => {
    void read();
    return phone.onFront(() => void read());
  }, [phone, read]);
  return [use, read];
}

function ShiftPage() {
  const { desk, phone, clock, go } = useApp();
  const { t } = useText();
  const view = useDesk();
  const { time, shift, held } = view;
  const isLongPastEnd = useIsLongPastEnd();
  const [position] = usePositionUse();
  const words = { title: t("shift.track.title"), line: t("shift.track.line") };
  const follow = async () => {
    if ((await phone.position.permission()) !== "ALLOWED") return;
    await phone.position.startShift(words).catch(() => false);
  };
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
          await follow();
          void desk.heartbeat(desk.newKey()).catch(() => undefined);
        })
      }
      onBreak={() =>
        saving.save(async () => {
          await desk.keepTime({ ...time, breakSinceMs: clock.nowMs() });
          tell("BREAK");
          await phone.position.endShift();
        })
      }
      onResume={() =>
        saving.save(async () => {
          await desk.keepTime({ ...time, breakSinceMs: null });
          tell("RESUME");
          await follow();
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
  const { desk, phone, clock, go } = useApp();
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
      onHandIn={() => go.open({ name: "soon", title: "end.handIn" })}
      onBack={go.back}
      onEnd={() =>
        saving.save(async () => {
          const atMs = clock.nowMs();
          const workedMs = Math.max(0, atMs - (time.startedAtMs ?? atMs));
          await phone.position.endShift();
          await desk.keepTime({ startedAtMs: null, breakSinceMs: null });
          void desk.server.shift.step("END", desk.newKey()).catch(() => undefined);
          setEnded({ atMs, workedMs });
          void desk.wake();
        })
      }
    />
  );
}

export function WhatPage(props: {
  readonly isFirstTime: boolean;
  readonly onRead?: (read: NoticeRead) => Promise<void>;
}) {
  const { phone, clock, go, noticeReadAtMs } = useApp();
  const [page, setPage] = useState<NoticePage>("WHAT");
  const saving = useSaving(() => setPage("RIGHTS"));
  const { onRead } = props;
  const finish = async () => {
    if (onRead) await saving.save(() => onRead({ atMs: clock.nowMs(), version: NOTICE_VERSION }));
    else go.back();
  };
  if (saving.page) return saving.page;
  return (
    <WhatWeRecord
      page={page}
      isFirstTime={props.isFirstTime}
      readAtMs={noticeReadAtMs}
      onPage={setPage}
      onRead={async () => {
        if ((await phone.position.permission()) === "ALLOWED") return finish();
        setPage("POSITION");
      }}
      onAskPosition={async () => {
        const answer = await phone.position.ask();
        if (answer === "BLOCKED" && !props.isFirstTime) await phone.open.appSettings();
        await finish();
      }}
      onWithoutPosition={finish}
      onBack={props.isFirstTime ? null : go.back}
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
  return (
    <Help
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
