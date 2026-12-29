import { useContext, useEffect, useMemo, useState } from "react";

import { RoleContext, useText } from "../../i18n/translate";
import { NotAvailable } from "../../screens/jobs";
import {
  type NoticePage,
  Notices,
  type PositionUse,
  Settings,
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
import { type NoticeRead, NOTICE_VERSION } from "../preferences";
import { useOnline, useStatus, useView, useWork } from "../useWork";
import { Loading, NotSaved } from "./Small";

/** Runs what a press stores. When the phone cannot, the page says so and the same press works later. */
export function useSaving(onBack: () => void) {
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
  const { desk } = useWork();
  const view = useView();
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

export function RecordsPage() {
  const { desk, go } = useWork();
  const { handIn } = useView();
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
      onSend={() => desk.wakeNow()}
      onRecord={() => go.open({ name: "myRecord" })}
      onClock={() => go.open({ name: "clock" })}
      onBack={go.back}
    />
  );
}

export function ClockPage() {
  const { phone, desk, go } = useWork();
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

export function MyRecordPage() {
  const { go } = useWork();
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

export function OneRecordPage(props: { readonly sequence: number }) {
  const { desk, go } = useWork();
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

export function NoticesPage(props: { readonly onParcel: (parcelId: string) => void }) {
  const { desk, go } = useWork();
  const [notices, setNotices] = useState<Awaited<
    ReturnType<typeof desk.server.notices.list>
  > | null>(null);
  const load = useMemo(() => async () => setNotices(await desk.server.notices.list()), [desk]);
  useEffect(() => void load(), [load]);
  return (
    <Notices
      notices={notices}
      onOpen={({ parcelId }) => parcelId !== null && props.onParcel(parcelId)}
      onRetry={load}
      onBack={go.back}
    />
  );
}

export function SettingsPage() {
  const { preferences, changePreferences, version, go } = useWork();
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

export function usePositionUse(): readonly [PositionUse, () => Promise<void>] {
  const { phone } = useWork();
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

export function WhatPage(props: {
  readonly isFirstTime: boolean;
  readonly onRead?: (read: NoticeRead) => Promise<void>;
}) {
  const { phone, clock, go, noticeReadAtMs } = useWork();
  const [page, setPage] = useState<NoticePage>("WHAT");
  const saving = useSaving(() => setPage("RIGHTS"));
  const isShop = useContext(RoleContext) === "SHOP";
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
        if (isShop || (await phone.position.permission()) === "ALLOWED") return finish();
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
