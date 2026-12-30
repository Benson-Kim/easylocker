import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { type Language, LanguageContext } from "../i18n/translate";
import { newId } from "../offline/crypto";
import type { FieldStart } from "../offline/startField";
import { RiderDesk } from "../rider/riderDesk";
import { RiderWork } from "../rider/RiderWork";
import type { Preferences } from "../screens/me";
import {
  CannotTell,
  KeyLost,
  NoServer,
  PairPhone,
  type PairState,
  PhoneOfAnother,
  StoreLocked,
} from "../screens/start";
import { pairPhone } from "../server/pairPhone";
import type { Place } from "../server/places";
import { type Person, Session } from "../server/session";
import { ChoosePlace } from "../shop/flows/ChoosePlace";
import { Pins } from "../shop/pins";
import { ShopDesk } from "../shop/shopDesk";
import { ShopWork } from "../shop/ShopWork";
import { startNotice } from "../startNotice";
import { Shell, type ShellState } from "../ui/shell";
import type { AppRecords } from "../work/appRecords";
import type { Environment } from "./environment";
import {
  FIRST_PREFERENCES,
  keepPreferences,
  type NoticeRead,
  readPreferences,
} from "./preferences";
import { servicesFor } from "./services";
import { SignInFlow } from "./SignInFlow";

export type { Environment } from "./environment";

/** Whom this phone speaks for: one rider, or one shop whoever stands at the counter. */
const OWNER = "phone_owner";
const PLACE = "place";

type Unready = Exclude<FieldStart, { readonly state: "READY" }>;
type Pairable = Extract<FieldStart, { readonly pairing: unknown }>;

interface Opened {
  readonly records: AppRecords;
  readonly read: NoticeRead | null;
}

type Gate =
  | { readonly at: "STARTING" | "CANNOT_TELL" | "NO_SERVER" | "SIGN_IN" | "OF_ANOTHER" }
  | { readonly at: "NOT_READY"; readonly start: Unready }
  | { readonly at: "PLACE"; readonly person: Person }
  | {
      readonly at: "PAIR";
      readonly start: Pairable;
      readonly person: Person;
      readonly place: Place | null;
    }
  | (Opened & { readonly at: "RIDER"; readonly desk: RiderDesk })
  | (Opened & { readonly at: "SHOP"; readonly desk: ShopDesk });

/** Decides what the phone can do now, and lets the rider or the shop in. */
export function Root(props: { readonly environment: Environment }) {
  const { environment } = props;
  const { keys, phone, clock, random, address } = environment;
  const [preferences, setPreferences] = useState<Preferences>(FIRST_PREFERENCES);
  const [gate, setGate] = useState<Gate>({ at: "STARTING" });
  const services = useMemo(
    () => (address === null ? null : servicesFor(environment, address)),
    [environment, address],
  );

  const knowsOfLoss = useRef(false);
  const begin = useCallback(async () => {
    if (services === null) return setGate({ at: "NO_SERVER" });
    try {
      const { start, records } = await services.start();
      const person = await services.session.person();
      const place = JSON.parse((await keys.read(PLACE)) ?? "null") as Place | null;
      if (start.state === "STORE_LOCKED") return setGate({ at: "NOT_READY", start });
      if (start.state === "PAIR_AGAIN" && !knowsOfLoss.current) {
        return setGate({ at: "NOT_READY", start });
      }
      if (start.state === "READY" && place !== null) {
        const options = await services.deskOptions(start.core, records);
        const desk = new ShopDesk({
          ...options,
          place,
          session: services.session,
          api: services.api,
          pins: new Pins(keys, random, clock),
        });
        const read = await records.read<NoticeRead>("app_state", "notice");
        return setGate({ at: "SHOP", desk, records, read });
      }
      if (person === null) return setGate({ at: "SIGN_IN" });
      if (start.state !== "READY") {
        const isSignedIn = (await Session.tokenIn(keys, clock)) !== null;
        if (!isSignedIn) return setGate({ at: "SIGN_IN" });
        if (person.role === "SHOP" && place === null) return setGate({ at: "PLACE", person });
        const speaksFor = person.role === "SHOP" ? place : null;
        return setGate({ at: "PAIR", start, person, place: speaksFor });
      }
      const owner = await keys.read(OWNER);
      if (owner === null) await keys.write(OWNER, person.id);
      else if (owner !== person.id) return setGate({ at: "OF_ANOTHER" });
      const options = await services.deskOptions(start.core, records);
      const desk = new RiderDesk({ ...options, rider: person });
      const read = await records.read<NoticeRead>("app_state", "notice");
      setGate({ at: "RIDER", desk, records, read });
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
  const signOut = async () => {
    await services?.session.signOut(newId(environment.random));
    await begin();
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
        return <SignInFlow session={services.session} random={environment.random} onDone={begin} />;
      case "OF_ANOTHER":
        return <PhoneOfAnother onOther={signOut} />;
      case "NOT_READY":
        return (
          <NotReady
            start={gate.start}
            onPair={() => {
              knowsOfLoss.current = true;
              return begin();
            }}
          />
        );
      case "PLACE":
        return (
          <ChoosePlace
            api={services.api}
            clock={clock}
            onChosen={async (place) => {
              await keys.write(PLACE, JSON.stringify(place));
              await begin();
            }}
            onOther={signOut}
          />
        );
      case "PAIR":
        return (
          <PairFlow
            name={gate.place?.name ?? gate.person.name}
            isShop={gate.place !== null}
            isAgain={gate.start.state === "PAIR_AGAIN"}
            environment={environment}
            pair={(key) => {
              const facts = {
                appVersion: environment.version,
                model: null,
                ...(gate.place === null ? {} : { locationId: gate.place.id }),
              };
              return pairPhone(gate.start.pairing, services.api, facts, key);
            }}
            onPaired={async () => {
              if (gate.place === null) await keys.write(OWNER, gate.person.id);
              await begin();
            }}
            onNotThis={async () => {
              if (gate.start.state === "NOT_PAIRED") await keys.remove(PLACE);
              await signOut();
            }}
          />
        );
      case "RIDER":
      case "SHOP": {
        const shared = {
          records: gate.records,
          firstRead: gate.read,
          environment,
          preferences,
          changePreferences,
          shell,
        };
        return gate.at === "RIDER" ? (
          <RiderWork {...shared} desk={gate.desk} signOut={signOut} />
        ) : (
          <ShopWork
            {...shared}
            desk={gate.desk}
            session={services.session}
            signOut={() => gate.desk.nobody()}
          />
        );
      }
    }
  };
  return (
    <LanguageContext.Provider value={preferences.language}>
      <Shell.Provider value={shell}>{page()}</Shell.Provider>
    </LanguageContext.Provider>
  );
}

function PairFlow(props: {
  readonly name: string;
  readonly isShop: boolean;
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
      name={props.name}
      isShop={props.isShop}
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

function NotReady(props: { readonly start: Unready; readonly onPair: () => Promise<void> }) {
  const notice = startNotice(props.start);
  if (notice.page === "STORE_LOCKED") return <StoreLocked deviceId={notice.deviceId} />;
  const unsent = notice.page === "KEY_LOST" ? notice.unsent : 0;
  return <KeyLost unsent={unsent} onPair={props.onPair} />;
}
