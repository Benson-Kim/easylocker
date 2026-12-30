import type { ReactNode } from "react";

import * as closing from "../src/screens/shop/closing";
import * as counter from "../src/screens/shop/counter";
import * as out from "../src/screens/shop/handOut";
import * as people from "../src/screens/shop/people";
import * as pin from "../src/screens/shop/pin";
import { StaysWithYou } from "../src/screens/stays";
import { RidersToday } from "../src/screens/shop/riders";
import * as paper from "../src/screens/paper";
import * as hand from "../src/screens/handOff";
import type { NotFound, ShopParcel } from "../src/shop/shopDesk";
import { EVIDENCE } from "../src/shop/shelves";
import type { Translate } from "../src/i18n/translate";
import { Button } from "../src/ui/basics";
import { Square } from "../src/ui/square";
import { initialsOf } from "../src/ui/parts";
import { SHOP_TABS } from "../src/ui/field";
import { answered, NOT_AVAILABLE } from "../src/work/answer";
import type { Custody } from "../src/work/parcelBook";
import {
  COMING,
  DETAILS,
  KEVIN,
  MARY,
  OTHER_MARY,
  PETERS,
  PLACE_STATE,
  ROSE,
  SHOP,
  squareOf,
} from "./sample/shop";
import { at, NOW } from "./sample/work";

const no = () => undefined;
const DAY = 86_400_000;

const custody = (parcelId: string, more: Partial<Custody> = {}): Custody => ({
  parcelId,
  takenAtMs: at(10, 20),
  takenFrom: { kind: "RIDER", id: KEVIN.id },
  release: null,
  takeState: "CONFIRMED",
  takeSequence: 1,
  lastTry: null,
  ...more,
});
const peters: ShopParcel = {
  parcelId: "p-peter",
  number: "4820552831074",
  shelf: "B3",
  custody: custody("p-peter"),
  detail: PETERS,
  canHandOver: true,
  isKept: false,
  goesBack: false,
  mustStay: false,
};
const brians: ShopParcel = {
  ...peters,
  parcelId: "p-brian",
  number: "4821664055237",
  shelf: null,
  custody: custody("p-brian", { takeState: "WAITING", takenAtMs: at(-20) }),
  detail: DETAILS[1] ?? null,
  canHandOver: false,
};
const own: ShopParcel = { ...brians, detail: null };
const evidence: ShopParcel = {
  ...peters,
  parcelId: "p-kept",
  number: "4818207193600",
  shelf: EVIDENCE,
  isKept: true,
  detail: { ...PETERS, isKeptAsEvidence: true, lastDayMs: null },
};
const late: ShopParcel = {
  ...peters,
  parcelId: "p-late",
  number: "4819883402760",
  detail: { ...PETERS, lastDayMs: at(20) - DAY },
  goesBack: true,
};
const all = [late, brians, peters, evidence];
const lost: NotFound = { parcelId: "p-kept", atMs: at(-4), reference: null };
const place = answered(PLACE_STATE, NOW);

const today: counter.ShopTodayProps = {
  name: SHOP.name,
  here: all.length,
  noShelf: 0,
  expected: 6,
  holds: [],
  late: 1,
  lastDay: 1,
  unconfirmed: 0,
  refused: [],
  notFound: [],
  numberOf: () => "4818207193600",
  place,
  hours: { state: "OPEN", at: "20:00" },
  isOnline: true,
  isStale: false,
  isPaused: false,
  isEvening: false,
  closedAtMs: null,
  onScan: no,
  onCustomer: no,
  onList: no,
  onHolds: no,
  onRefused: no,
  onLookAgain: no,
  onEndDay: no,
  onSend: no,
};
const list = {
  parcels: all,
  filter: "ALL" as const,
  lost: new Set(["p-kept"]),
  asOfMs: NOW,
  onFilter: no,
  onOpen: no,
  onFind: no,
  onScan: no,
};
const one: counter.OneParcelProps = {
  parcel: peters,
  takenBy: MARY.name,
  isLost: false,
  isOnline: true,
  onCustomer: no,
  onSeller: no,
  onTake: no,
  onShelf: no,
  onLost: no,
  onFound: no,
  onBack: no,
};
const who = {
  why: "START" as const,
  people: [MARY, ROSE],
  duty: { kind: "SERVING", person: MARY, sinceMs: at(8, 2), lastActMs: NOW } as const,
  isOnline: true,
  refused: null,
  onPick: no,
  onNew: no,
  onWatch: no,
  onBack: null,
};

const typing = {
  name: ROSE.name,
  state: { kind: "TYPING" },
  nowMs: () => NOW,
  onPin: async () => undefined,
  onForgot: no,
  onGoOn: no,
  onBack: no,
} as const;

const none = {
  name: ROSE.name,
  why: "NONE_YET",
  isOnline: true,
  keeper: null,
  onCode: no,
  onKeeper: no,
  onGoOn: no,
  onBack: no,
} as const;
const hold = {
  parcelId: "p-peter",
  why: "NO_CODE",
  sinceMs: at(14, 10),
  by: MARY.name,
  number: peters.number,
  person: PETERS.person,
  shelf: "B3",
} as const;
const fetching = {
  delivery: { person: PETERS.person, place: null, directions: null, number: peters.number },
  shelf: "B3",
  pays: false,
  isScanned: false,
  onScan: no,
  onNotFound: no,
  onHold: no,
  onSomeoneElse: no,
  onBack: no,
};
const taking = {
  side: "SHOP",
  from: KEVIN.name,
  parcels: COMING,
  square: squareOf({ step: "TAKEN" }),
  footer: <Button label="OK" onPress={no} />,
} as const;
const passing = {
  side: "SHOP",
  parcels: COMING.map((parcel) => ({ ...parcel, line: "Kevin Otieno" })),
  odd: null,
  onChange: no,
  onScan: no,
  onNext: no,
  onBack: no,
} as const;

/** What the frame has on a shop's phone and not on a rider's. */
export const shopShell = (t: Translate) => ({
  tabs: SHOP_TABS,
  initials: initialsOf(SHOP.name),
  duty: { words: t("duty.serving", { name: MARY.name }), onChange: no },
});

interface ShopState {
  readonly frame: string;
  readonly isOffline?: boolean;
  readonly show: () => ReactNode;
}
const s = (frame: string, show: () => ReactNode, isOffline = false): ShopState => ({
  frame,
  show,
  isOffline,
});

export const shopStates: Readonly<Record<string, ShopState>> = {
  "s2-place": s("S2-Place", () => (
    <people.PickPlace places={answered([SHOP], NOW)} onChosen={no} onRetry={no} onOther={no} />
  )),
  "s2-places": s("S2-Place", () => (
    <people.PickPlace
      places={answered([SHOP, { ...SHOP, id: "shop-2", name: "Kiosk 14" }], NOW)}
      onChosen={no}
      onRetry={no}
      onOther={no}
    />
  )),
  "s2-no-place": s("S2-PlaceStates", () => (
    <people.PickPlace places={answered([], NOW)} onChosen={no} onRetry={no} onOther={no} />
  )),
  "duty-start": s("S2-Duty", () => <people.WhoIsHere {...who} duty={null} />),
  "duty-quiet": s("S2-Duty", () => <people.WhoIsHere {...who} why="QUIET" />),
  "duty-same-name": s("new", () => (
    <people.WhoIsHere {...who} people={[MARY, OTHER_MARY]} why="NEW_DAY" />
  )),
  "duty-needed": s("new", () => (
    <people.WhoIsHere {...who} why="NEEDED" onWatch={null} onBack={no} />
  )),
  "duty-offline": s("S2-PlaceStates", () => <people.WhoIsHere {...who} isOnline={false} />, true),
  "duty-not-here": s("S2-PlaceStates", () => <people.WhoIsHere {...who} refused="NOT_HERE" />),
  "duty-cannot-tell": s("new", () => <people.WhoIsHere {...who} refused="NO_NETWORK" />, true),
  "pin-type": s("new", () => <pin.TypePin {...typing} />),
  "pin-wrong": s("new", () => <pin.TypePin {...typing} state={{ kind: "WRONG", triesLeft: 2 }} />),
  "pin-wait": s("new", () => (
    <pin.TypePin {...typing} state={{ kind: "WAIT", untilMs: NOW + 95_000 }} />
  )),
  "pin-keeper": s("new", () => (
    <pin.TypePin {...typing} name={MARY.name} clearsFor={ROSE.name} onForgot={null} />
  )),
  "pin-make": s("new", () => (
    <pin.MakePin name={ROSE.name} onMade={async () => undefined} onLater={no} />
  )),
  "pin-none": s("new", () => <pin.NoPin {...none} />),
  "pin-forgot": s("new", () => (
    <pin.NoPin {...none} why="FORGOT" keeper={MARY.name} isOnline={false} />
  )),
  "duty-leave": s("new", () => <people.LeavePhone name={MARY.name} onLeave={no} onBack={no} />),
  pa2: s("PA2-Home", () => <counter.ShopToday {...today} />),
  "pa2-attention": s("PA2-Attention", () => (
    <counter.ShopToday
      {...today}
      holds={[hold]}
      refused={[custody("p-kept")]}
      notFound={[lost]}
      unconfirmed={4}
      noShelf={3}
      isPaused
    />
  )),
  "pa2-evening": s("PA2-Evening", () => <counter.ShopToday {...today} isEvening />),
  "pa2-closed": s("PE-Closed", () => <counter.ShopToday {...today} closedAtMs={at(19, 55)} />),
  "pa2-offline": s("PA2-Offline", () => <counter.ShopToday {...today} isOnline={false} />, true),
  "pa2-first": s("PA2-States", () => (
    <counter.ShopToday {...today} here={0} expected={0} late={0} lastDay={0} />
  )),
  "pa2-stale": s("PA2-States", () => <counter.ShopToday {...today} isStale place={null} />, true),
  "pa2-stopping": s("PA3-Closed", () => (
    <counter.ShopToday
      {...today}
      place={answered({ ...PLACE_STATE, status: "suspended" }, NOW)}
      hours={{ state: "CLOSED_TODAY", at: null }}
    />
  )),
  "stays-shop": s("new", () => <StaysWithYou number="4820552831074" onPolice={no} onBack={no} />),
  "pa2-fault": s("PA3-Closed", () => (
    <counter.ShopToday {...today} place={answered({ ...PLACE_STATE, status: "fault" }, NOW)} />
  )),
  pa5: s("PA5-List", () => <counter.ShopList {...list} />),
  "pa5-own": s("PA5-States", () => (
    <counter.ShopList {...list} parcels={[own]} asOfMs={null} lost={new Set()} />
  )),
  "pa5-none": s("PA5-More", () => <counter.ShopList {...list} parcels={[]} />),
  "pa5-find": s("PA6-Find", () => (
    <counter.FindParcel parcels={all} onFound={no} onScan={no} onBack={no} start="310" />
  )),
  "pa5-find-none": s("PA5-States", () => (
    <counter.FindParcel parcels={all} onFound={no} onScan={no} onBack={no} start="00000" />
  )),
  "pa5-one": s("PA5-Detail", () => <counter.OneParcel {...one} />),
  "pa5-one-no-check": s("PA6-NoCheck", () => <counter.OneParcel {...one} parcel={own} />),
  "pa5-one-late": s("PA5-More", () => <counter.OneParcel {...one} parcel={late} />),
  "pa5-one-kept": s("PA5-More", () => <counter.OneParcel {...one} parcel={evidence} />),
  "pa5-one-lost": s("PA5-States", () => <counter.OneParcel {...one} isLost />),
  "pa5-one-coming": s("PA2-ScannedNew", () => (
    <counter.OneParcel {...one} parcel={{ ...peters, custody: null, shelf: null }} />
  )),
  "pa5-unknown": s("PA5-States", () => (
    <counter.UnknownHere number="4820331649520" gone={null} onSquare={no} onBack={no} />
  )),
  "pa5-gone": s("PA6-Blocked", () => (
    <counter.UnknownHere
      number="4820331649520"
      gone={{ to: "customer", atMs: at(11, 40) }}
      onSquare={no}
      onBack={no}
    />
  )),
  "pa5-look": s("PA5-Missing", () => (
    <counter.CannotFind
      state={{ kind: "LOOK" }}
      shelf="C1"
      number={peters.number}
      onStill={no}
      onFound={no}
      onBack={no}
    />
  )),
  "pa5-look-kept": s("new", () => (
    <counter.CannotFind
      state={{ kind: "KEPT" }}
      shelf="C1"
      number={peters.number}
      onStill={no}
      onFound={no}
      onBack={no}
    />
  )),
  "pa4-shelf": s("PA4-Change", () => (
    <counter.PutOnShelf
      parcels={[peters, brians]}
      names={["A", "B", "Back room 2"]}
      onSave={no}
      onLater={no}
    />
  )),
  "p-more": s("new", () => <counter.ShopMore name={SHOP.name} onOpen={no} />),
  "p-hours": s("new", () => <counter.ShopHours place={place} onRetry={no} onBack={no} />),
  "p-hours-none": s(
    "new",
    () => <counter.ShopHours place={{ state: "NO_NETWORK" }} onRetry={no} onBack={no} />,
    true,
  ),
  "pa3-took": s("PA3-Done", () => <hand.TookThem {...taking} answer="CONFIRMED" />),
  "pa3-took-offline": s("PA3-Offline", () => <hand.TookThem {...taking} answer="WAITING" />, true),
  "pa3-off": s("PA3-Problems", () => (
    <hand.TakeOneOff from={KEVIN.name} parcels={COMING} onOff={no} onBack={no} />
  )),
  "pa3-who": s("PA3-Problems", () => (
    <hand.WhoIsIt
      title="Take parcels in"
      heading="take.who"
      line="take.who.line"
      met={[KEVIN]}
      onPick={no}
      onBack={no}
    />
  )),
  "pa3-who-nobody": s("new", () => (
    <hand.WhoIsIt
      title="Take parcels in"
      heading="take.who"
      line="take.who.line"
      met={[]}
      onPick={no}
      onBack={no}
    />
  )),
  "pb3-riders": s("PB3-List", () => (
    <RidersToday
      leaving={answered(
        [{ id: "1", rider: KEVIN, carrier: null, atMs: at(17), parcelIds: ["a", "b"] }],
        NOW,
      )}
      onArrives={no}
      onTakes={no}
      onRetry={no}
    />
  )),
  "pb3-riders-unknown": s("new", () => (
    <RidersToday leaving={NOT_AVAILABLE} onArrives={no} onTakes={no} onRetry={no} />
  )),
  "pb3-choose": s("PB3-Scan", () => (
    <hand.ChooseToPass {...passing} chosen={new Set(["p-dress"])} />
  )),
  "pb3-choose-odd": s("PB3-States", () => (
    <hand.ChooseToPass
      {...passing}
      chosen={new Set()}
      odd={<hand.OddOne odd={{ kind: "UNKNOWN", number: "4820331649520" }} />}
    />
  )),
  "pb3-none": s("new", () => (
    <hand.ChooseToPass {...passing} parcels={[]} chosen={new Set()} side="RIDER" />
  )),
  "pb3-waits": s("PB3-States", () => (
    <hand.SomeoneWaits number="4820331649520" onGive={no} onLeave={no} />
  )),
  "pb3-square": s("PB3-Agree", () => (
    <hand.ShowSquare
      side="SHOP"
      square={squareOf({
        parcels: Array.from({ length: 10 }, () => COMING)
          .flat()
          .slice(0, 10),
      })}
      parcels={COMING}
      onScanTheirs={no}
      onPhoneOff={no}
      onBack={no}
    />
  )),
  "pb3-square-large": s("new", () => (
    <Square text={squareOf()} label="They scan this square" startsLarge />
  )),
  "pb3-given": s("PB3-Given", () => (
    <hand.PassedOn
      side="SHOP"
      to={KEVIN.name}
      given={2}
      left={1}
      atMs={NOW}
      isSaidByBoth
      answer="CONFIRMED"
      onDone={no}
    />
  )),
  "pb3-unconfirmed": s("PB3-Unconfirmed", () => (
    <hand.PassedOn
      side="SHOP"
      to={KEVIN.name}
      given={2}
      left={0}
      atMs={NOW}
      isSaidByBoth={false}
      answer="WAITING"
      onDone={no}
    />
  )),
  pa6: s("PA6-Look", () => <out.FetchIt {...fetching} />),
  "pa6-pay": s("PA6-LookPay", () => <out.FetchIt {...fetching} pays isScanned />),
  "pb1-else": s("PB1-States", () => (
    <out.SomeoneCollects named={undefined} onNamed={no} onOther={no} onNoCode={no} onBack={no} />
  )),
  "pb1-nobody": s("PB1-Name", () => (
    <out.SomeoneCollects
      named={null}
      saidAtMs={at(13, 2)}
      onNamed={no}
      onOther={no}
      onNoCode={no}
      onBack={no}
    />
  )),
  "pa6-named": s("PA6-Look", () => (
    <out.FetchIt {...fetching} named={{ name: "Otieno Odhiambo", sinceMs: at(9) }} />
  )),
  "pb1-named": s("PB1-Name", () => (
    <out.SomeoneCollects
      named={{ name: "Otieno Odhiambo", sinceMs: at(9) }}
      onNamed={no}
      onOther={no}
      onNoCode={no}
      onBack={no}
    />
  )),
  "pa6-hold": s("PA6-Hold", () => (
    <out.OnHold
      holds={[hold, { ...hold, parcelId: "p-brian", why: "SELLER", person: null }]}
      onOpen={no}
      onEnd={no}
      onNew={no}
      onBack={no}
    />
  )),
  "pa6-hold-none": s("new", () => (
    <out.OnHold holds={[]} onOpen={no} onEnd={no} onNew={no} onBack={no} />
  )),
  "pb9-what": s("PB9-What", () => (
    <out.WhatIsWrong
      number={peters.number}
      isTooLate={false}
      onTakeBack={no}
      onTheyKeep={no}
      onBack={no}
    />
  )),
  "pb9-late": s("PB9-States", () => (
    <out.WhatIsWrong number={peters.number} isTooLate onTakeBack={no} onTheyKeep={no} onBack={no} />
  )),
  "pb9-case": s("PB9-Saved", () => (
    <out.AfterProblem
      number={peters.number}
      isBack
      reference="C7WT 34NP"
      answer="CONFIRMED"
      onNext={no}
    />
  )),
  "pb9-call": s("new", () => (
    <out.AfterProblem
      number={peters.number}
      isBack={false}
      reference={null}
      answer="CONFIRMED"
      onNext={no}
    />
  )),
  "pb10-back": s("PB10-Saved", () => (
    <out.GoesBack number={peters.number} answer="WAITING" onNext={no} />
  )),
  "dead-shop": s("PC3-Dead", () => <paper.DeadPhone side="SHOP" onCopy={no} onBack={no} />),
  "dead-copy": s("PC3-States", () => (
    <paper.ListToCopy
      groups={[{ name: "B3", numbers: ["4820552831074", "4821664055237"] }]}
      onBack={no}
    />
  )),
  pe: s("PE-Start", () => <CloseStart />),
  "pe-full": s("new", () => <CloseStart isFull shelves={6} />),
  "pe-none": s("new", () => <CloseStart shelves={0} holds={0} unconfirmed={0} notSent={0} />),
  "pe-count": s("PE-Shelves", () => (
    <closing.CountShelf
      shelf="B3"
      at={1}
      of={3}
      isAgain={false}
      onCounted={no}
      onBack={no}
      start="2"
    />
  )),
  "pe-again": s("new", () => (
    <closing.CountShelf shelf="" at={2} of={3} isAgain onCounted={no} onBack={no} />
  )),
  "pe-fewer": s("PE-Differ", () => (
    <closing.WhichAreThere shelf="B3" parcels={[peters, brians]} onDone={no} onBack={no} />
  )),
  "pe-look": s("new", () => <closing.LookForOne shelf="B3" number={peters.number} onAnswer={no} />),
  "pe-closed": s("PE-Closed", () => (
    <closing.DayClosed
      atMs={at(19, 55)}
      by={MARY.name}
      here={all.length}
      unconfirmed={4}
      lost={1}
      notSent={2}
      onDone={no}
    />
  )),
};

function CloseStart(props: Partial<Parameters<typeof closing.CloseStart>[0]>) {
  return (
    <closing.CloseStart
      shelves={2}
      isFull={false}
      holds={1}
      unconfirmed={4}
      notSent={3}
      onStart={no}
      onOnlyChanged={no}
      onHolds={no}
      onSend={no}
      onClose={no}
      onBack={no}
      {...props}
    />
  );
}
