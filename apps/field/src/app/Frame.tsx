import {
  type ReactNode,
  useCallback,
  useEffect,
  useMemo,
  useState,
  useSyncExternalStore,
} from "react";

import { useText } from "../i18n/translate";
import { back, open, type Stack, swap, top } from "../navigation/stack";
import type { Battery, Phone } from "../phone/ports";
import type { Preferences } from "../screens/me";
import { Stopped } from "../screens/records";
import { PairWaits } from "../screens/start";
import { runningNotice } from "../startNotice";
import { Shell, type ShellState } from "../ui/shell";
import { syncWords } from "../ui/syncWords";
import type { AppRecords } from "../work/appRecords";
import type { WorkDesk } from "./desk";
import type { Environment } from "./environment";
import { NOTICE_VERSION, type NoticeRead } from "./preferences";
import { type Go, WorkContext, type WorkValue } from "./useWork";

const LOW_PERCENT = 10;
const LOOK_AGAIN_MS = 60_000;

/** Low once is enough: after the list has been written down, the page does not come back. */
function useBatteryLow(phone: Phone): readonly [Battery | null, () => void] {
  const [battery, setBattery] = useState<Battery | null>(null);
  const [isDone, setDone] = useState(false);
  useEffect(() => {
    const read = () => void phone.battery().then(setBattery, () => undefined);
    read();
    const handle = setInterval(read, LOOK_AGAIN_MS);
    return () => clearInterval(handle);
  }, [phone]);
  const isLow = battery !== null && battery.percent <= LOW_PERCENT && !battery.isCharging;
  return [isLow && !isDone ? battery : null, () => setDone(true)];
}

interface Named {
  readonly name: string;
}

export interface FrameProps<Desk, Route extends Named> {
  readonly desk: Desk;
  readonly records: AppRecords;
  readonly firstRead: NoticeRead | null;
  readonly environment: Environment;
  readonly preferences: Preferences;
  readonly changePreferences: (preferences: Preferences) => void;
  readonly shell: ShellState;
  readonly signOut: () => Promise<void>;
  readonly home: Route;
  readonly routes: {
    readonly records: Route;
    readonly notices: Route;
    readonly help: Route;
    readonly tab: (tab: string) => Route;
  };
  /** On a phone that several people share: who is there now, and where that is changed. */
  readonly duty?: { readonly words: string; readonly route: Route };
  /** In the middle of a hand-over nothing else may take the page. */
  readonly isBusy: (route: Route) => boolean;
  readonly pages: {
    readonly privacy: (onRead: (read: NoticeRead) => Promise<void>) => ReactNode;
    readonly battery: (percent: number, onWritten: () => void) => ReactNode;
    readonly route: (route: Route) => ReactNode;
  };
  /** Asked once, as soon as the store has been read. */
  readonly first?: () => Route | null;
}

/** What riders and shops have in common: where I am, whether it is sent, and what stops the work. */
export function Frame<Desk extends WorkDesk, Route extends Named>(props: FrameProps<Desk, Route>) {
  const { desk, records, environment, preferences, changePreferences, signOut } = props;
  const { home, routes, pages, first } = props;
  const { phone, clock, supportNumber, version } = environment;
  const words = useText();
  const [stack, setStack] = useState<Stack<Route>>([home]);
  const [read, setRead] = useState(props.firstRead);
  const [battery, writtenDown] = useBatteryLow(phone);
  const [hasAsked, setAsked] = useState(false);
  const status = useSyncExternalStore(desk.core.status.subscribe, desk.core.status.getSnapshot);
  const view = useSyncExternalStore(desk.subscribe, desk.getView);
  const isOnline = useSyncExternalStore(phone.onNetwork, phone.isOnline);

  useEffect(() => desk.start(), [desk]);
  useEffect(() => {
    const handle = setInterval(() => void desk.core.status.refresh(), LOOK_AGAIN_MS);
    return () => clearInterval(handle);
  }, [desk]);

  const go = useMemo<Go<Route>>(
    () => ({
      open: (route) => setStack((now) => open(now, route)),
      swap: (route) => setStack((now) => swap(now, route)),
      back: () => setStack((now) => back(now, home) ?? now),
      home: () => setStack([home]),
    }),
    [home],
  );
  const noticeReadAtMs = read?.atMs ?? null;
  const work = useMemo<WorkValue<Desk, Route>>(
    () => ({
      desk,
      phone,
      clock,
      go,
      preferences,
      changePreferences,
      supportNumber,
      version,
      signOut,
      noticeReadAtMs,
    }),
    [
      desk,
      phone,
      clock,
      go,
      preferences,
      changePreferences,
      supportNumber,
      version,
      signOut,
      noticeReadAtMs,
    ],
  );
  const leaveTab = useCallback(
    (tab: string) => {
      if (tab === home.name) return false;
      setStack([home]);
      return true;
    },
    [home],
  );
  const dutyLine = ({ words: said, route }: NonNullable<typeof props.duty>) => ({
    words: said,
    onChange: () => go.open(route),
  });
  const shell: ShellState = {
    ...props.shell,
    ...(props.duty === undefined ? {} : { duty: dutyLine(props.duty) }),
    sync: syncWords(status, isOnline, clock.nowMs(), words),
    openTab: (tab) => setStack([routes.tab(tab)]),
    leaveTab,
    openRecords: () => go.open(routes.records),
    openNotices: () => go.open(routes.notices),
    openHelp: () => go.open(routes.help),
  };

  useEffect(() => {
    if (!view.isRead || hasAsked) return;
    const route = first?.() ?? null;
    if (route !== null) setStack((now) => open(now, route));
    setAsked(true);
  }, [view.isRead, hasAsked, first]);

  const route = top(stack);
  const page = () => {
    if (route.name === routes.help.name) return pages.route(route);
    const notice = runningNotice(status);
    if (notice?.page === "STOPPED") {
      return <Stopped why={notice.why} deviceId={desk.deviceId} unsent={status.pendingCount} />;
    }
    if (read === null || read.version < NOTICE_VERSION) {
      return pages.privacy(async (now) => {
        await records.write("app_state", "notice", now);
        setRead(now);
      });
    }
    if (notice?.page === "WAITS_FOR_APPROVAL") {
      return (
        <PairWaits
          left={status.leftCount}
          onAskAgain={() => desk.heartbeat(desk.newKey()).then(() => desk.wake())}
        />
      );
    }
    if (battery !== null && !props.isBusy(route))
      return pages.battery(battery.percent, writtenDown);
    return <Page key={JSON.stringify(stack)}>{pages.route(route)}</Page>;
  };
  return (
    <WorkContext.Provider value={work}>
      <Shell.Provider value={shell}>{page()}</Shell.Provider>
    </WorkContext.Provider>
  );
}

/** A page starts anew when it is opened again, and stays as it is while it only changes. */
const Page = (props: { readonly children: ReactNode }) => <>{props.children}</>;
