import { type ReactNode, useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { View } from "react-native";

import type { Environment } from "../app/environment";
import { WhatPage } from "../app/flows/CommonPages";
import { Frame, type FrameProps } from "../app/Frame";
import { SignInFlow } from "../app/SignInFlow";
import { useOnline } from "../app/useWork";
import { RoleContext, useText } from "../i18n/translate";
import { type WhyAsk, WhoIsHere } from "../screens/shop/people";
import type { Session } from "../server/session";
import { SHOP_TABS, type ShopTab } from "../ui/field";
import { initialsOf } from "../ui/parts";
import type { ShellState } from "../ui/shell";
import { ShopBattery, ShopPage } from "./flows/Pages";
import { isSameDay } from "./closing";
import { makesRecords, type ShopRoute } from "./route";
import type { ShopDesk } from "./shopDesk";
import { useCounter, useShop } from "./useShop";

const HOME: ShopRoute = { name: "today" };
const LOOK_AGAIN_MS = 30_000;
const ROUTES: FrameProps<ShopDesk, ShopRoute>["routes"] = {
  records: { name: "records" },
  notices: { name: "notices" },
  help: { name: "help", kind: null },
  tab: (tab) => ({ name: tab as ShopTab }),
};

type Given = "records" | "firstRead" | "preferences" | "changePreferences" | "signOut";
type Props = Pick<FrameProps<ShopDesk, ShopRoute>, Given> & {
  readonly desk: ShopDesk;
  readonly session: Session;
  readonly environment: Environment;
  readonly shell: ShellState;
};

export function ShopWork(props: Props) {
  return (
    <RoleContext.Provider value="SHOP">
      <Counter {...props} />
    </RoleContext.Provider>
  );
}

function Counter(props: Props) {
  const { desk } = props;
  const { t } = useText();
  const { duty } = useSyncExternalStore(desk.subscribe, desk.getView);
  const words =
    duty === null
      ? t("duty.title")
      : duty.kind === "WATCHING"
        ? t("duty.watching")
        : t("duty.serving", { name: duty.person.name });
  return (
    <Frame
      {...props}
      shell={{ ...props.shell, tabs: SHOP_TABS, initials: initialsOf(desk.place.name) }}
      duty={{ words, route: { name: "duty" } }}
      home={HOME}
      routes={ROUTES}
      isBusy={makesRecords}
      first={(): ShopRoute | null => {
        const [toGive] = desk.getView().toGive;
        return toGive === undefined ? null : { name: "handOut", parcelId: toGive.custody.parcelId };
      }}
      pages={{
        privacy: (onRead) => <WhatPage isFirstTime onRead={onRead} />,
        battery: (percent, onWritten) => <ShopBattery percent={percent} onWritten={onWritten} />,
        route: (route) => (
          <OnDuty session={props.session} environment={props.environment} route={route}>
            <ShopPage route={route} />
          </OnDuty>
        ),
      }}
    />
  );
}

/**
 * Nobody works under a name that somebody else left. The question comes in front of the page, and
 * the page begins again after it: what a customer had typed is gone with the person who was there.
 */
function OnDuty(props: {
  readonly session: Session;
  readonly environment: Environment;
  readonly route: ShopRoute;
  readonly children: ReactNode;
}) {
  const { route } = props;
  const { desk, clock, phone, go } = useShop();
  const { duty, people, isRead } = useCounter();
  const isOnline = useOnline();
  const [mustAsk, setMustAsk] = useState(() => desk.mustAskWho());
  const [isNew, setNew] = useState(false);
  const [refused, setRefused] = useState<"NOT_HERE" | "NO_NETWORK" | null>(null);
  const look = useCallback(() => setMustAsk(desk.mustAskWho()), [desk]);
  useEffect(() => {
    look();
    const handle = setInterval(look, LOOK_AGAIN_MS);
    const stop = phone.onFront(look);
    return () => {
      clearInterval(handle);
      stop();
    };
  }, [look, phone, duty]);

  const isChosen = route.name === "duty";
  const isNeeded = makesRecords(route) && duty?.kind !== "SERVING";
  if (route.name === "help" || !(isRead && (mustAsk || isChosen || isNeeded))) {
    return (
      <View
        style={{ flex: 1 }}
        onStartShouldSetResponderCapture={() => {
          desk.touch();
          return false;
        }}
      >
        {props.children}
      </View>
    );
  }
  const goOn = () => {
    setRefused(null);
    if (isChosen) go.back();
  };
  if (isNew) {
    return (
      <SignInFlow
        session={props.session}
        random={props.environment.random}
        onDone={async () => {
          const answer = await desk.welcome();
          setNew(false);
          if (answer === "WELCOME") return goOn();
          setRefused(answer);
        }}
        onLeave={() => setNew(false)}
      />
    );
  }
  const why: WhyAsk = mustAsk
    ? duty === null
      ? "START"
      : isSameDay(duty.lastActMs, clock.nowMs())
        ? "QUIET"
        : "NEW_DAY"
    : isNeeded
      ? "NEEDED"
      : "CHOSEN";
  return (
    <WhoIsHere
      why={why}
      people={people}
      duty={duty}
      isOnline={isOnline}
      refused={refused}
      onPick={async (person) => {
        await desk.serve(person);
        goOn();
      }}
      onNew={() => {
        setRefused(null);
        setNew(true);
      }}
      onWatch={
        makesRecords(route)
          ? null
          : async () => {
              await desk.watch();
              goOn();
            }
      }
      onBack={mustAsk && !makesRecords(route) ? null : go.back}
    />
  );
}
