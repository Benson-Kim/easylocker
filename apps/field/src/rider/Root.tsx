import {
  type ReactNode,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";

import { type Language, LanguageContext, useText } from "../i18n/translate";
import { back, open, START, type Stack, swap, top, toTab } from "../navigation/stack";
import { httpSyncTransport } from "../offline/adapters/httpSyncTransport";
import { newId, signerFrom } from "../offline/crypto";
import { readLogOwner } from "../offline/eventLog";
import type {
  Clock,
  DurableStore,
  RandomSource,
  SecureKeyStore,
  SigningKeys,
  SyncTransport,
  TextFile,
  Timer,
} from "../offline/ports";
import { type FieldStart, startField } from "../offline/startField";
import type { StoreOpening } from "../offline/storage/openStore";
import { signRequest } from "../offline/wire/deviceRequest";
import type { Battery, Phone } from "../phone/ports";
import type { Preferences } from "../screens/me";
import { Stopped } from "../screens/records";
import {
  CannotTell,
  KeyLost,
  NoServer,
  PairPhone,
  type PairState,
  PairWaits,
  PhoneOfAnother,
  PhoneTaken,
  type PhoneState,
  SignInCode,
  SignInPhone,
  StoreLocked,
} from "../screens/start";
import { ApiClient } from "../server/apiClient";
import { fetchCodes } from "../server/fetchCodes";
import { pairPhone } from "../server/pairPhone";
import { type Rider, Session } from "../server/session";
import { runningNotice, startNotice } from "../startNotice";
import { Shell, type ShellState } from "../ui/shell";
import { syncWords } from "../ui/syncWords";
import { AppRecords } from "../work/appRecords";
import { keepingOutcomes } from "../work/outcomes";
import type { ServerWork } from "../work/ports";
import { BatteryPage, Page, WhatPage } from "./flows/Pages";
import {
  FIRST_PREFERENCES,
  keepPreferences,
  NOTICE_VERSION,
  type NoticeRead,
  readPreferences,
} from "./preferences";
import { RiderDesk } from "./riderDesk";
import { AppContext, type AppValue, type Go } from "./useApp";

export interface Environment {
  readonly phone: Phone;
  readonly keys: SecureKeyStore;
  readonly signingKeys: SigningKeys;
  readonly marker: TextFile;
  readonly openStore: () => Promise<StoreOpening>;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  /** Null when this build names no server that it may use. */
  readonly address: string | null;
  readonly fetch: typeof globalThis.fetch;
  readonly server: ServerWork;
  readonly version: string;
  readonly supportNumber: string | null;
  /** Only the preview gives one, in place of the network. */
  readonly transport?: SyncTransport;
  /** Shown on top of every page. The app itself gives none. */
  readonly mark?: ReactNode;
}

const OWNER = "phone_owner";

type Gate =
  | { readonly at: "STARTING" | "CANNOT_TELL" | "NO_SERVER" | "SIGN_IN" | "OF_ANOTHER" }
  | { readonly at: "NOT_READY"; readonly start: Exclude<FieldStart, { state: "READY" }> }
  | {
      readonly at: "PAIR";
      readonly start: Extract<FieldStart, { pairing: unknown }>;
      readonly rider: Rider;
    }
  | {
      readonly at: "WORK";
      readonly desk: RiderDesk;
      readonly records: AppRecords;
      readonly read: NoticeRead | null;
    };

/** Decides what the phone can do now, and lets the rider in. */
export function Root(props: { readonly environment: Environment }) {
  const { environment } = props;
  const { keys, phone, clock, address } = environment;
  const [preferences, setPreferences] = useState<Preferences>(FIRST_PREFERENCES);
  const [gate, setGate] = useState<Gate>({ at: "STARTING" });
  const services = useMemo(
    () => (address === null ? null : wire(environment, address)),
    [environment, address],
  );

  const begin = useCallback(async () => {
    if (services === null) return setGate({ at: "NO_SERVER" });
    try {
      const { start, records } = await services.startField();
      const rider = await services.session.rider();
      if (start.state === "STORE_LOCKED") return setGate({ at: "NOT_READY", start });
      if (rider === null) return setGate({ at: "SIGN_IN" });
      if (start.state !== "READY") {
        const isSignedIn = (await Session.tokenIn(keys, clock)) !== null;
        if (start.state === "PAIR_AGAIN" && start.unsentEvents !== 0) {
          return setGate({ at: "NOT_READY", start });
        }
        return setGate(isSignedIn ? { at: "PAIR", start, rider } : { at: "SIGN_IN" });
      }
      const owner = await keys.read(OWNER);
      if (owner === null) await keys.write(OWNER, rider.id);
      else if (owner !== rider.id) return setGate({ at: "OF_ANOTHER" });
      const desk = await services.openDesk(start.core, records, rider);
      const read = await records.read<NoticeRead>("app_state", "notice");
      setGate({ at: "WORK", desk, records, read });
    } catch {
      setGate({ at: "CANNOT_TELL" });
    }
  }, [services, keys, clock]);

  useEffect(() => {
    void readPreferences(keys)
      .then(setPreferences)
      .finally(() => void begin());
  }, [keys, begin]);

  const changePreferences = useCallback(
    (next: Preferences) => {
      setPreferences(next);
      void keepPreferences(keys, next);
    },
    [keys],
  );
  const callSupport = () => {
    if (environment.supportNumber !== null) void phone.open.dialler(environment.supportNumber);
  };
  const other: Language = preferences.language === "en" ? "sw" : "en";
  const shell: ShellState = {
    mark: environment.mark,
    now: () => clock.nowMs(),
    initials: "",
    sync: { tone: null, icon: "dash", words: "" },
    newNotices: 0,
    openTab: () => undefined,
    leaveTab: () => false,
    openRecords: () => undefined,
    openNotices: () => undefined,
    openHelp: () => undefined,
    callSupport,
    hasSupport: environment.supportNumber !== null,
    otherLanguage: {
      name: other === "sw" ? "Kiswahili" : "English",
      choose: () => changePreferences({ ...preferences, language: other }),
    },
  };

  const page = (): ReactNode => {
    if (services === null) return <NoServer />;
    switch (gate.at) {
      case "STARTING":
        return null;
      case "NO_SERVER":
        return <NoServer />;
      case "CANNOT_TELL":
        return <CannotTell onRetry={begin} />;
      case "SIGN_IN":
        return <SignInFlow session={services.session} environment={environment} onDone={begin} />;
      case "OF_ANOTHER":
        return (
          <PhoneOfAnother
            onOther={async () => {
              await services.session.signOut(newId(environment.random));
              await begin();
            }}
          />
        );
      case "NOT_READY":
        return <NotReady start={gate.start} onChanged={begin} />;
      case "PAIR":
        return (
          <PairFlow
            rider={gate.rider}
            isAgain={gate.start.state === "PAIR_AGAIN"}
            environment={environment}
            pair={(key) => pairPhone(gate.start.pairing, services.api, facts(environment), key)}
            onPaired={async () => {
              await keys.write(OWNER, gate.rider.id);
              await begin();
            }}
            onNotThis={async () => {
              await services.session.signOut(newId(environment.random));
              await begin();
            }}
          />
        );
      case "WORK":
        return (
          <Working
            desk={gate.desk}
            records={gate.records}
            firstRead={gate.read}
            environment={environment}
            preferences={preferences}
            changePreferences={changePreferences}
            shell={shell}
            signOut={async () => {
              await phone.position.endShift();
              await services.session.signOut(newId(environment.random));
              await begin();
            }}
          />
        );
    }
  };
  return (
    <LanguageContext.Provider value={preferences.language}>
      <Shell.Provider value={shell}>{page()}</Shell.Provider>
    </LanguageContext.Provider>
  );
}

const facts = ({ version }: Environment) => ({ appVersion: version, model: null });

function wire(environment: Environment, address: string) {
  const { keys, signingKeys, clock, timer, random, fetch, marker, server, phone } = environment;
  const api = new ApiClient({
    address,
    fetch,
    timer,
    token: () => Session.tokenIn(keys, clock),
  });
  let records: AppRecords | null = null;
  let store: DurableStore | null = null;
  const http = httpSyncTransport({
    url: `${address}/device-events`,
    fetch,
    sign: async (body) => {
      const key = await signingKeys.find();
      return key === null ? null : signRequest("sync", body, signerFrom(key));
    },
  });
  const transport = keepingOutcomes(environment.transport ?? http, () => records);
  return {
    api,
    session: new Session(api, keys, clock),
    async startField() {
      const openStore = async () => {
        const opening = await environment.openStore();
        if (opening.state === "OPEN") store = opening.store;
        return opening;
      };
      const start = await startField({
        openStore,
        keys,
        signingKeys,
        marker,
        transport,
        clock,
        timer,
        random,
      });
      if (store === null) return { start, records: noRecords };
      records = new AppRecords(store);
      return { start, records };
    },
    async openDesk(
      core: Extract<FieldStart, { state: "READY" }>["core"],
      kept: AppRecords,
      rider: Rider,
    ) {
      const owner = await kept.within(readLogOwner);
      const key = await signingKeys.find();
      if (owner === null || key === null) throw new Error("the pairing changed while starting");
      const { deviceId } = owner;
      const codes = () =>
        fetchCodes({ api, deviceId, signer: signerFrom(key), grants: core.grants, records: kept });
      const options = { core, deviceId, rider, records: kept, server, phone, clock };
      return new RiderDesk({ ...options, fetchCodes: codes });
    },
  };
}

const noRecords = new AppRecords({
  transaction: () => Promise.reject(new Error("the store is not open")),
});

function SignInFlow(props: {
  readonly session: Session;
  readonly environment: Environment;
  readonly onDone: () => Promise<void>;
}) {
  const { session, environment, onDone } = props;
  const [phone, setPhone] = useState("");
  const [page, setPage] = useState<"PHONE" | "CODE" | "TAKEN">("PHONE");
  const [state, setState] = useState<PhoneState>({ kind: "READY" });
  const [code, setCode] = useState<"TYPING" | "NOT_RIGHT" | "NO_NETWORK">("TYPING");
  const key = () => newId(environment.random);

  const ask = async (number: string) => {
    setPhone(number);
    const answer = await session.requestCode(number, key());
    if (answer === "DONE") {
      setState({ kind: "READY" });
      setCode("TYPING");
      return setPage("CODE");
    }
    setPage("PHONE");
    if (answer.kind === "BAD_PHONE") return setState({ kind: "READY", isBad: true });
    if (answer.kind === "NOT_RIGHT") return setState({ kind: "BROKEN", reference: null });
    setState(answer);
  };
  if (page === "TAKEN") return <PhoneTaken onBack={() => setPage("PHONE")} />;
  if (page === "CODE") {
    return (
      <SignInCode
        phoneEnding={phone.replace(/\D/g, "").slice(-3)}
        state={code}
        onCode={async (typed) => {
          const answer = await session.signIn(phone, typed, key());
          if (answer === "DONE") return onDone();
          if (answer.kind === "NOT_RIGHT") return setCode("NOT_RIGHT");
          if (answer.kind === "NO_NETWORK") return setCode("NO_NETWORK");
          setPage("PHONE");
          setState(answer.kind === "BAD_PHONE" ? { kind: "READY", isBad: true } : answer);
        }}
        onNewCode={() => ask(phone)}
        onChangePhone={() => setPage("PHONE")}
      />
    );
  }
  return (
    <SignInPhone
      key={state.kind}
      state={state}
      start={phone}
      onSend={ask}
      onPhoneTaken={() => setPage("TAKEN")}
    />
  );
}

function PairFlow(props: {
  readonly rider: Rider;
  readonly isAgain: boolean;
  readonly environment: Environment;
  readonly pair: (key: string) => ReturnType<typeof pairPhone>;
  readonly onPaired: () => Promise<void>;
  readonly onNotThis: () => Promise<void>;
}) {
  const [key] = useState(() => newId(props.environment.random));
  const [state, setState] = useState<PairState>({ kind: "READY" });
  return (
    <PairPhone
      state={state}
      name={props.rider.name}
      isAgain={props.isAgain}
      onPair={async () => {
        const answer = await props.pair(key);
        if (answer.state === "PAIRED") return props.onPaired();
        if (answer.state === "SIGN_IN_AGAIN") return props.onNotThis();
        if (answer.state === "NO_NETWORK") return setState({ kind: "NO_NETWORK" });
        if (answer.state === "NOT_SAVED") return setState({ kind: "FULL" });
        setState({
          kind: "BROKEN",
          reference: answer.state === "BROKEN" ? answer.reference : null,
        });
      }}
      onNotThis={props.onNotThis}
    />
  );
}

function NotReady(props: {
  readonly start: Exclude<FieldStart, { readonly state: "READY" }>;
  readonly onChanged: () => Promise<void>;
}) {
  const { start, onChanged } = props;
  const [sending, setSending] = useState<"NO" | "TRIED" | "NO_NETWORK">("NO");
  const notice = startNotice(start);
  if (notice.page === "STORE_LOCKED") return <StoreLocked deviceId={notice.deviceId} />;
  return (
    <KeyLost
      unsent={notice.page === "KEY_LOST" ? notice.unsent : 0}
      sending={sending}
      onPair={onChanged}
      onSend={async () => {
        const outbox = start.state === "PAIR_AGAIN" ? start.outbox : null;
        const report = await outbox?.send();
        if (report?.outcome === "IN_SYNC") return onChanged();
        const isNetwork = report?.outcome === "NO_ANSWER" || report?.outcome === "BUSY";
        setSending(isNetwork ? "NO_NETWORK" : "TRIED");
      }}
    />
  );
}

const LOW_PERCENT = 10;
const LOOK_AGAIN_MS = 60_000;

/** Low once is enough: after the rider has written the list down, it does not come back. */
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

function Working(props: {
  readonly desk: RiderDesk;
  readonly records: AppRecords;
  readonly firstRead: NoticeRead | null;
  readonly environment: Environment;
  readonly preferences: Preferences;
  readonly changePreferences: (preferences: Preferences) => void;
  readonly shell: ShellState;
  readonly signOut: () => Promise<void>;
}) {
  const { desk, records, environment, preferences, changePreferences, signOut } = props;
  const { phone, clock, supportNumber, version } = environment;
  const words = useText();
  const [stack, setStack] = useState<Stack>(START);
  const [read, setRead] = useState(props.firstRead);
  const [battery, writtenDown] = useBatteryLow(phone);
  const status = useSyncExternalStore(desk.core.status.subscribe, desk.core.status.getSnapshot);
  const view = useSyncExternalStore(desk.subscribe, desk.getView);
  const isOnline = useSyncExternalStore(phone.onNetwork, phone.isOnline);

  useEffect(() => desk.start(), [desk]);
  useEffect(() => {
    const handle = setInterval(() => void desk.core.status.refresh(), LOOK_AGAIN_MS);
    return () => clearInterval(handle);
  }, [desk]);

  const go = useMemo<Go>(
    () => ({
      open: (route) => setStack((now) => open(now, route)),
      swap: (route) => setStack((now) => swap(now, route)),
      back: () => setStack((now) => back(now) ?? now),
      home: () => setStack(START),
    }),
    [],
  );
  const app = useMemo<AppValue>(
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
      noticeReadAtMs: read?.atMs ?? null,
    }),
    [desk, phone, clock, go, preferences, changePreferences, supportNumber, version, signOut, read],
  );
  const leaveTab = useCallback((tab: string) => {
    if (tab === "today") return false;
    setStack(START);
    return true;
  }, []);
  const shell: ShellState = {
    ...props.shell,
    initials: desk.rider.name
      .split(" ")
      .map((part) => part.charAt(0))
      .slice(0, 2)
      .join(""),
    sync: syncWords(status, isOnline, clock.nowMs(), words),
    openTab: (tab) => setStack(toTab(tab)),
    leaveTab,
    openRecords: () => go.open({ name: "records" }),
    openNotices: () => go.open({ name: "notices" }),
    openHelp: () => go.open({ name: "help", kind: null }),
  };

  const isOnShift = view.time.startedAtMs !== null && view.time.breakSinceMs === null;
  useEffect(() => {
    if (view.isRead && !isOnShift) void phone.position.endShift();
  }, [view.isRead, isOnShift, phone]);

  const route = top(stack);
  const notice = runningNotice(status);
  const isHelp = route.name === "help";
  const toGive = view.toGive[0];
  const asksFirst = useRef(false);
  const mustAsk = view.isRead && !asksFirst.current && toGive !== undefined;
  useEffect(() => {
    if (!view.isRead) return;
    if (mustAsk && toGive !== undefined) {
      setStack((now) => open(now, { name: "deliver", parcelId: toGive.custody.parcelId }));
    }
    asksFirst.current = true;
  }, [view.isRead, mustAsk, toGive]);

  const page = () => {
    if (isHelp) return <Page route={route} />;
    if (notice?.page === "STOPPED") {
      return <Stopped why={notice.why} deviceId={desk.deviceId} unsent={status.pendingCount} />;
    }
    if (read === null || read.version < NOTICE_VERSION) {
      return (
        <WhatPage
          isFirstTime
          onRead={async (now) => {
            await records.write("app_state", "notice", now);
            setRead(now);
          }}
        />
      );
    }
    if (notice?.page === "WAITS_FOR_APPROVAL") {
      return <PairWaits onAskAgain={() => desk.heartbeat(desk.newKey()).then(() => desk.wake())} />;
    }
    const isBusy =
      route.name === "deliver" || route.name === "collect" || route.name === "couldNot";
    if (battery !== null && !isBusy) {
      return <BatteryPage percent={battery.percent} onWritten={writtenDown} />;
    }
    return <Page key={JSON.stringify(stack)} route={route} />;
  };
  return (
    <AppContext.Provider value={app}>
      <Shell.Provider value={shell}>{page()}</Shell.Provider>
    </AppContext.Provider>
  );
}
