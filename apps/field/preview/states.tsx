import type { ReactNode } from "react";

import type { FieldStatus } from "../src/offline/statusFeed";
import type { DeviceEvent } from "../src/offline/wire/deviceEvent";
import * as collect from "../src/screens/collect";
import * as door from "../src/screens/handover";
import { Changed } from "../src/screens/changed";
import * as home from "../src/screens/home";
import * as jobs from "../src/screens/jobs";
import * as me from "../src/screens/me";
import * as out from "../src/screens/shop/handOut";
import * as paper from "../src/screens/paper";
import * as pay from "../src/screens/payment";
import * as records from "../src/screens/records";
import * as hand from "../src/screens/handOff";
import * as trip from "../src/screens/trips";
import { dayOf, type SeenTrip, type TripNow } from "../src/rider/trips";
import { COMING, squareOf } from "./sample/shop";
import * as scan from "../src/screens/scan";
import * as start from "../src/screens/start";
import * as not from "../src/screens/waiting";
import { MyVisits, OneVisit } from "../src/screens/visits";
import type { KeptVisit } from "../src/work/ports";
import { VISIT_RULES } from "../src/work/visits";
import { answered, NOT_AVAILABLE } from "../src/work/answer";
import type { Custody } from "../src/work/parcelBook";
import type { Visit } from "../src/work/visits";
import { shopStates } from "./shopStates";
import {
  at,
  brian,
  keptVisits,
  njeri,
  NOW,
  notices,
  offer,
  peter,
  RIDER,
  shift,
  trips,
} from "./sample/work";

const no = () => undefined;
const MINUTE = 60_000;
const HOUR = 60 * MINUTE;

export const WELL: FieldStatus = {
  pendingCount: 0,
  leftCount: 0,
  oldestUnsyncedAgeMs: null,
  queueAlert: null,
  syncing: false,
  lastSync: { outcome: "IN_SYNC", atMs: NOW },
  deviceStatus: "ACTIVE",
  stopped: null,
  clockOffsetMs: null,
  serverMissesDeletedEvents: false,
  log: { state: "SOUND", repaired: false },
  isCurrent: true,
};
const waiting = (n: number): FieldStatus => ({
  ...WELL,
  pendingCount: n,
  oldestUnsyncedAgeMs: 10 * MINUTE,
  lastSync: { outcome: "IN_SYNC", atMs: at(14, 2) },
});
const old: FieldStatus = {
  ...waiting(6),
  oldestUnsyncedAgeMs: 20 * HOUR,
  lastSync: { outcome: "IN_SYNC", atMs: at(-6, 20) },
};

const myVisits = {
  visits: answered<readonly KeptVisit[]>(keptVisits, NOW),
  most: 50,
  waiting: 0,
  numberOf: (parcelId: string) => (parcelId === "p-peter" ? "4820552831074" : null),
  onOpen: no,
  onRetry: no,
  onBack: no,
};

const toPeter: door.Delivery = {
  person: "Peter Kiprono",
  place: "Thika Landless",
  directions: "Near the water tank, brown door",
  number: "4820552831074",
};
const toBrian: door.Delivery = {
  person: "Brian Mutua",
  place: "Thika Section 9",
  directions: "Blue gate after the church",
  number: "4821664055237",
};
const nobody: door.Delivery = {
  person: null,
  place: null,
  directions: null,
  number: "4822110577945",
};

const custody = (parcelId: string, more: Partial<Custody> = {}): Custody => ({
  parcelId,
  takenAtMs: at(11, 5),
  takenFrom: null,
  takeState: "CONFIRMED",
  takeSequence: 1,
  release: null,
  lastTry: null,
  ...more,
});
const release = (more: Partial<NonNullable<Custody["release"]>>) => ({
  sequence: 9,
  atMs: at(13, 50),
  to: { kind: "LOCATION", id: "shop" } as const,
  kind: "TRANSFER",
  isProven: false,
  recordState: "UNCONFIRMED" as const,
  gaveAtMs: null,
  stillHereAtMs: null,
  ...more,
});
const held = (
  delivery: door.Delivery,
  more: Partial<home.Held> = {},
  of: Partial<Custody> = {},
): home.Held => ({
  custody: custody(delivery.number ?? "x", of),
  delivery,
  size: "Small",
  dueAtMs: null,
  paysSeller: false,
  ...more,
});
const bag = [
  held(toBrian, { paysSeller: true, dueAtMs: at(16) }),
  held(toPeter),
  held(nobody, { size: null }),
];
const given = held(nobody, {}, { release: release({}) });
const refused = held(toPeter, {}, { release: release({ recordState: "REFUSED", isProven: true }) });
const used = held(
  nobody,
  {},
  { release: release({ recordState: "SENT", isProven: true, stillHereAtMs: at(14, 9) }) },
);

const visit: Visit = {
  id: "v",
  parcelId: "p",
  arrivedAtMs: at(14, 2),
  position: { lat_e7: 1, lon_e7: 1, accuracy_m: 10 },
  distanceM: 40,
  calls: [
    { atMs: at(14, 3), result: "NO_ANSWER" },
    { atMs: at(14, 6), result: "DIALLER" },
  ],
  claimedPaidAtMs: null,
  recordKey: "k",
  leftAtMs: null,
};
const quiet: Visit = { ...visit, calls: [] };
const waited: Visit = {
  ...visit,
  calls: [...visit.calls, { atMs: at(14, 10), result: "DIALLER" }],
};

const line = (
  sequence: number,
  kind: string,
  state: records.ShownRecord["state"],
  more: Partial<records.ShownRecord> = {},
): records.ShownRecord => ({
  event: {
    sequence,
    kind,
    occurred_at_ms: at(14) - sequence * 20 * MINUTE,
    payload: {},
  } as unknown as DeviceEvent,
  state,
  reason: null,
  number: "4821664055237",
  person: "Brian Mutua",
  ...more,
});
const lines = [
  line(1, "HANDOVER", "CONFIRMED"),
  line(2, "TRANSFER", "UNCONFIRMED", { number: "4820991760388", person: null }),
  line(3, "HANDOVER", "REFUSED", {
    reason: "NOT_HOLDER",
    number: "4820552831074",
    person: "Peter Kiprono",
  }),
  line(4, "ATTEMPT_FAILED", "WAITING"),
  line(5, "COLLECT", "SENT"),
  line(6, "MANUAL", "CONFIRMED"),
];

const work = answered({ jobs: [brian, peter, njeri], offers: [offer], blocked: null }, NOW);
const today: home.TodayProps = {
  name: RIDER.name,
  worksFor: RIDER.worksFor,
  held: bag,
  unconfirmed: 0,
  refused: [],
  openVisit: null,
  notSentInList: 0,
  work,
  shift: answered(shift, NOW),
  isOnline: true,
  isStale: false,
  isPaused: false,
  askStillWorking: false,
  onScan: no,
  onHolding: no,
  onRefused: no,
  onJob: no,
  onJobs: no,
  onVisit: no,
  onShift: no,
  onSend: no,
  onRetry: no,
};
const holding = {
  onHandIn: no,
  onTake: no,
  held: bag,
  unconfirmed: [],
  isOnline: true,
  onOpen: no,
  onRefused: no,
  onStillHere: no,
  onScan: no,
  onMissing: no,
};
const doorway = {
  delivery: toPeter,
  arrivedAtMs: at(13, 2),
  pay: null,
  isPaid: true,
  where: "40 m from the pin",
  isScanned: false,
  onScan: no,
  onNotThere: no,
  onSomeoneElse: no,
  onNobody: no,
  onNotSafe: no,
  onBack: no,
};
const POCHI = {
  amount: "KES 1,500",
  kind: "POCHI",
  number: "0700 000 000",
  name: "Njeri",
} as const;
const TILL = { ...POCHI, kind: "TILL", number: "000 000", name: "Njeri Fabrics" } as const;
const proof = {
  step: "DIGITS",
  purpose: "DELIVER",
  triesLeft: 5,
  number: "4820552831074",
  onDone: no,
  onNoCode: no,
  onBack: no,
} as const;
const keep = (obstacle: door.Obstacle, purpose: "DELIVER" | "COLLECT" = "DELIVER") => (
  <door.Keep obstacle={obstacle} purpose={purpose} onAgain={no} onGoOn={no} onResend={no} />
);
const booked = njeri.parcels[0]?.booked ?? null;
const inHand = {
  delivery: toPeter,
  isSealed: false,
  mustPay: false,
  onNext: no,
  onNotOrdered: no,
  onDamaged: no,
  onBack: no,
};
const measured = { sidesMm: [310, 240, 90], weightG: 2_400 } as const;
const measure = {
  measured,
  booked: booked ?? { name: "Small", size: { lengthMm: 1, widthMm: 1, heightMm: 1, weightG: 1 } },
  onNext: no,
  onMeasureAgain: no,
  onDamaged: no,
  onLeave: no,
};
const looking = {
  number: "4821709364412",
  booked: measure.booked,
  onNext: no,
  onMeasure: no,
  onDamaged: no,
  onBack: no,
};
const detail = {
  job: brian,
  asOfMs: NOW,
  isOnline: true,
  isStillHere: true,
  onMap: no,
  onCall: no,
  onArrived: no,
  onTheyAreHere: no,
  onGiveBack: no,
  onBack: no,
};
const oneOffer = { offer, seenAtMs: at(13, 30), onTake: no, onDecline: no, onJob: no, onBack: no };
const wait = {
  saidAtMs: at(14, 5),
  isOnline: true,
  answer: "NONE",
  onLeave: no,
  onCheck: no,
} as const;
const camera = {
  title: "Scan",
  view: null,
  isLit: false,
  onLight: no,
  onType: no,
  onAllow: no,
  onBack: no,
};
const nobodyHome = {
  canCall: true,
  delivery: toBrian,
  onCall: no,
  onRecord: no,
  onLeave: no,
  onCame: no,
  onRefused: no,
  onNotSafe: no,
};
const attempt = { waitedMs: 9 * MINUTE, problem: null, isTold: true, onSave: no, onBack: no };
const myShift = {
  server: answered(shift, NOW),
  held: 2,
  position: "ON",
  isLongPastEnd: false,
  onStart: no,
  onBreak: no,
  onResume: no,
  onEnd: no,
  onHolding: no,
  onPosition: no,
  onRetry: no,
  onBack: no,
} as const;
const list = { onSend: no, onRecord: no, onClock: no, onBack: no };
const oneRecord = { onSide: no, onClock: no, onBack: no };
const read = {
  onPage: no,
  onRead: no,
  onAskPosition: no,
  onWithoutPosition: no,
  onBack: no,
  readAtMs: null,
};
const phoneStep = { onSend: no, onPhoneTaken: no };
const codeStep = {
  phoneEnding: "471",
  onCode: async () => undefined,
  onNewCode: no,
  onChangePhone: no,
};
const pairing = { name: RIDER.name, isAgain: false, onPair: no, onNotThis: no };

const tripDay = dayOf(trips, {
  held: [custody("p-brian"), custody("p-peter")],
  toGive: [],
  gone: [],
});
const seenTrip = (number: number): SeenTrip => ({
  id: `trip-${number}`,
  number,
  version: 1,
  isCancelled: false,
  parcelIds: ["a", "b", "c"],
});
const oneTrip = {
  of: 2,
  current: tripDay.current,
  onStop: no,
  onLoad: no,
  onBack: no,
} as const;
const hub = {
  leftOver: [],
  next: tripDay.next,
  onHandIn: no,
  onAlong: no,
  onLoad: no,
  onEnd: no,
  onBack: no,
} as const;
const ending = {
  held: [],
  unconfirmed: [],
  waiting: 0,
  onEnd: no,
  onHandIn: no,
  onBack: no,
} as const;

export interface State {
  readonly frame: string;
  readonly show: () => ReactNode;
  readonly status?: FieldStatus;
  readonly isOffline?: boolean;
  readonly isShop?: boolean;
}
const s = (frame: string, show: () => ReactNode, more: Partial<State> = {}): State => ({
  frame,
  show,
  ...more,
});
const OFFLINE = {
  status: { ...waiting(1), lastSync: { outcome: "IN_SYNC", atMs: at(13, 32) } },
  isOffline: true,
} as const;
const SAVED = { status: waiting(1) } as const;

export const states: Readonly<Record<string, State>> = {
  "s1-phone": s("S1-Phone", () => <start.SignInPhone {...phoneStep} state={{ kind: "READY" }} />),
  "s1-phone-bad": s("S1-Phone", () => (
    <start.SignInPhone {...phoneStep} start="07123" state={{ kind: "READY", isBad: true }} />
  )),
  "s1-offline": s("S1-States", () => (
    <start.SignInPhone {...phoneStep} state={{ kind: "NO_NETWORK" }} />
  )),
  "s1-wait": s("S1-States", () => (
    <start.SignInPhone {...phoneStep} state={{ kind: "WAIT", untilMs: at(14, 42) }} />
  )),
  "s1-broken": s("S1-States", () => (
    <start.SignInPhone {...phoneStep} state={{ kind: "BROKEN", reference: "MRQV 3YRK" }} />
  )),
  "s1-code": s("S1-Code", () => <start.SignInCode {...codeStep} start="123" state="TYPING" />),
  "s1-code-wrong": s("S1-Wrong", () => <start.SignInCode {...codeStep} state="NOT_RIGHT" />),
  "s1-code-offline": s("S1-Wrong", () => <start.SignInCode {...codeStep} state="NO_NETWORK" />),
  "s1-taken": s("FIX-S1-Phone-SimGone", () => <start.PhoneTaken onBack={no} />),
  "s1-old": s("S1-States", () => <start.TooOld onUpdate={no} />),
  "s2-pair": s("S2-Rider", () => <start.PairPhone {...pairing} state={{ kind: "READY" }} />),
  "s2-offline": s("S2-Rider", () => (
    <start.PairPhone {...pairing} state={{ kind: "NO_NETWORK" }} />
  )),
  "s2-full": s("S2-RiderStates", () => <start.PairPhone {...pairing} state={{ kind: "FULL" }} />),
  "s2-broken": s("S2-RiderStates", () => (
    <start.PairPhone {...pairing} state={{ kind: "BROKEN", reference: null }} />
  )),
  "s2-waits": s("S2-RiderStates", () => <start.PairWaits left={0} onAskAgain={no} />),
  "s2-waits-left": s("new", () => <start.PairWaits left={12} onAskAgain={no} />),
  "s2-another": s("new", () => <start.PhoneOfAnother onOther={no} />),
  "s2-key-lost": s("new", () => <start.KeyLost unsent={2} onPair={no} />),
  "s2-key-lost-clear": s("new", () => <start.KeyLost unsent={0} onPair={no} />),
  "s2-key-lost-gone": s("new", () => <start.KeyLost unsent={null} onPair={no} />),
  "s2-locked": s("new", () => (
    <start.StoreLocked deviceId="583f4714-2324-44b1-94ae-7e53d383d769" />
  )),
  "s2-cannot-tell": s("new", () => <start.CannotTell onRetry={no} />),
  "s2-no-server": s("new", () => <start.NoServer />),

  "r0-what": s("R0-Notice", () => (
    <me.WhatWeRecord {...read} page="WHAT" isFirstTime onBack={null} />
  )),
  "r0-rights": s("FIX-R0-Rights-TrueWords", () => (
    <me.WhatWeRecord {...read} page="RIGHTS" isFirstTime />
  )),
  "r0-position": s("R0-Position", () => <me.WhatWeRecord {...read} page="POSITION" isFirstTime />),
  "r0-again": s("R0-States", () => (
    <me.WhatWeRecord {...read} page="WHAT" isFirstTime={false} readAtMs={at(-540)} />
  )),

  "a2-today": s("A2-Home", () => <home.Today {...today} />),
  "a2-before": s("A2-Before", () => (
    <home.Today {...today} held={[]} shift={answered({ ...shift, state: "OFF" }, NOW)} />
  )),
  "a2-attention": s(
    "A2-Attention",
    () => (
      <home.Today
        {...today}
        refused={[refused]}
        held={[held(nobody, { dueAtMs: at(12) }), ...bag]}
      />
    ),
    { status: waiting(3) },
  ),
  "a2-offline": s(
    "A2-Offline",
    () => <home.Today {...today} isOnline={false} notSentInList={2} />,
    OFFLINE,
  ),
  "a2-loading": s("A2-States", () => <home.Today {...today} held={null} work={null} />),
  "a2-nothing": s("A2-States", () => (
    <home.Today
      {...today}
      held={[]}
      work={answered({ jobs: [], offers: [], blocked: null }, NOW)}
    />
  )),
  "a2-stale": s("A2-States", () => <home.Today {...today} isStale />, { status: old }),
  "a2-gone": s("E4-States", () => (
    <home.Today
      {...today}
      changes={
        <Changed
          change={{ parcelId: "p-1", isWithMe: false, correctedAtMs: at(9, 12), isByPerson: true }}
          number="4820552831074"
          onRead={no}
        />
      }
    />
  )),
  "a2-back": s("E4-States", () => (
    <home.Today
      {...today}
      changes={
        <Changed
          change={{ parcelId: "p-1", isWithMe: true, correctedAtMs: null, isByPerson: true }}
          number="4820552831074"
          onRead={no}
        />
      }
    />
  )),
  "a2-paused": s("E4-States", () => <home.Today {...today} isPaused />),
  "a2-error": s("A2-States", () => (
    <home.Today {...today} work={{ state: "FAILED", reference: "EX77 VMMF" }} />
  )),
  "a2-blocked": s("A2-States", () => (
    <home.Today
      {...today}
      work={answered(
        { jobs: [brian], offers: [], blocked: { paper: "Insurance", sinceMs: at(-40) } },
        NOW,
      )}
    />
  )),
  "a2-not-available": s("new", () => <home.Today {...today} work={NOT_AVAILABLE} />),
  "a2-visit": s("new", () => <home.Today {...today} openVisit={toBrian} />),
  "a2-battery": s(
    "FIX-A2-Battery-Low",
    () => (
      <home.BatteryLow percent={5} held={bag} waiting={3} isOnline onSend={no} onWritten={no} />
    ),
    { status: waiting(3) },
  ),
  "a2-battery-offline": s(
    "FIX-A2-Battery-Low",
    () => (
      <home.BatteryLow
        percent={5}
        held={[]}
        waiting={1}
        isOnline={false}
        onSend={no}
        onWritten={no}
      />
    ),
    OFFLINE,
  ),
  "a3-list": s("A3-List", () => <home.Holding {...holding} />),
  "a3-empty": s("A3-Empty", () => <home.Holding {...holding} held={[]} />),
  "a3-unconfirmed": s(
    "A3-Unconfirmed",
    () => <home.Holding {...holding} unconfirmed={[given]} />,
    SAVED,
  ),
  "a3-refused": s(
    "A3-States",
    () => (
      <home.Holding
        {...holding}
        held={[
          refused,
          used,
          held(toBrian, {}, { takeState: "WAITING", lastTry: { atMs: at(13), reason: "CLOSED" } }),
        ]}
      />
    ),
    OFFLINE,
  ),
  "a3-missing": s("A3-States", () => (
    <home.MissingParcel held={bag} state={{ kind: "ASK" }} onTell={no} onBack={no} />
  )),
  "a3-missing-cannot": s("new", () => (
    <home.MissingParcel held={bag} state={{ kind: "NOT_AVAILABLE" }} onTell={no} onBack={no} />
  )),
  "a3-missing-told": s("A3-States", () => (
    <home.MissingParcel
      held={bag}
      state={{ kind: "TOLD", reference: "XJDJ 9DCT" }}
      onTell={no}
      onBack={no}
    />
  )),

  "s4-scan": s("S4-Scan", () => <scan.ScanLabel {...camera} camera="LOOKING" />),
  "s4-dark": s("S4-States", () => <scan.ScanLabel {...camera} camera="DARK" isLit />),
  "s4-ask": s("new", () => <scan.ScanLabel {...camera} camera="ASK" />),
  "s4-blocked": s("S4-States", () => <scan.ScanLabel {...camera} camera="BLOCKED" />),
  "s4-broken": s("new", () => <scan.ScanLabel {...camera} camera="BROKEN" />),
  "s4-type": s("S4-Type", () => (
    <scan.TypeNumber start="482170936" onFound={no} onScan={no} onBack={no} />
  )),
  "s4-type-wrong": s("S4-States", () => (
    <scan.TypeNumber start="4821703964412" onFound={no} onScan={no} onBack={no} />
  )),
  "s4-not-mine": s("S4-States", () => (
    <scan.NotMine number="4818207193600" isInHand={null} onInHand={no} onDone={no} onBack={no} />
  )),
  "s4-in-bag": s("FIX-S4-InMyBag-WhatNow", () => (
    <scan.NotMine number="4818207193600" isInHand onInHand={no} onDone={no} onBack={no} />
  )),
  "s4-known": s("new", () => (
    <scan.KnownParcel
      delivery={toPeter}
      state="WITH_ME"
      since="11:05"
      onMain={no}
      onCouldNot={no}
      onBack={no}
    />
  )),
  "s4-to-collect": s("new", () => (
    <scan.KnownParcel
      delivery={nobody}
      state="TO_COLLECT"
      since={null}
      onMain={no}
      onCouldNot={no}
      onBack={no}
    />
  )),

  "a4-pick": s("A4-Pick", () => (
    <scan.ScanLabel {...camera} title="Collect" camera="LOOKING">
      <collect.ToCollect parcels={njeri.parcels} done={new Set(["p-dress"])} />
    </scan.ScanLabel>
  )),
  "a4-measure": s("A4-Measure", () => (
    <collect.Measure
      number="4821709364412"
      booked={measure.booked}
      start={["31", "24", "9", "2.4"]}
      onMeasured={no}
      onDamaged={no}
      onBack={no}
    />
  )),
  "a4-fits": s("A4-Fits", () => <collect.MeasureResult {...measure} />),
  "a4-too-big": s("A4-TooBig", () => (
    <collect.MeasureResult {...measure} measured={{ ...measured, weightG: 7_200 }} />
  )),
  "a4-no-scale": s("A4-More", () => (
    <collect.MeasureResult {...measure} measured={{ ...measured, weightG: null }} />
  )),
  "a4-outside": s("new", () => <collect.LookItOver {...looking} booked={null} onMeasure={null} />),
  "a4-look": s("new", () => <collect.LookItOver {...looking} />),
  "a4-look-picked": s("new", () => <collect.LookItOver {...looking} start="SHOEBOX" />),
  "a4-look-bigger": s("new", () => <collect.LookItOver {...looking} start="CRATE" />),
  "a4-damaged": s("D1-States", () => <collect.DamagedBefore onPacked={no} onLeave={no} />),
  "a4-code": s("A4-Code", () => (
    <door.TypeProof {...proof} step="CODE" purpose="COLLECT" start="48" />
  )),
  "a4-wrong": s("A4-Wrong", () => (
    <door.TypeProof {...proof} step="CODE" purpose="COLLECT" triesLeft={3} wasWrong />
  )),
  "a4-no-code": s("new", () => <collect.SellerNoCode onHasIt={no} onLeave={no} />),
  "a4-done": s("A4-Done", () => (
    <collect.Collected
      parcel={{ number: "4821709364412", goesTo: "Mama Njeri Shop, Section 9", by: "18:00" }}
      at="14:16"
      answer="CONFIRMED"
      onNext={no}
      onDone={no}
    />
  )),
  "a4-done-saved": s(
    "A4-More",
    () => (
      <collect.Collected
        parcel={{ number: "4821709364412", goesTo: null, by: null }}
        at="14:16"
        answer="WAITING"
        onNext={no}
        onDone={no}
      />
    ),
    OFFLINE,
  ),
  "a4-locked": s("A4-Problems", () => keep({ kind: "LOCKED" }, "COLLECT")),
  "a4-expired": s("A4-Problems", () => keep({ kind: "EXPIRED" }, "COLLECT")),
  "a4-used": s("new", () => keep({ kind: "USED", atMs: null }, "COLLECT")),
  "a4-no-check": s("new", () => keep({ kind: "NO_CHECK", isOnline: false }, "COLLECT"), OFFLINE),
  "a4-not-saved": s("new", () => keep({ kind: "NOT_SAVED", isFull: true }, "COLLECT")),
  "a4-other-rider": s("A4-Problems", () => (
    <collect.MayNotTake why="OTHER_RIDER" number="4818207193600" onAgain={no} onLeave={no} />
  )),
  "a4-fee": s("A4-Problems", () => (
    <collect.MayNotTake why="FEE" number="4820331649520" onAgain={no} onLeave={no} />
  )),
  "a4-first": s("A4-Problems", () => (
    <collect.MayNotTake why="FIRST_PARCEL" number="4819883402760" onAgain={no} onLeave={no} />
  )),
  "a4-not-ready": s("A4-NotReady", () => (
    <collect.NotCollected state="ASK" arrived="14:01" onSave={no} onDone={no} onBack={no} />
  )),
  "a4-not-ready-cannot": s("new", () => (
    <collect.NotCollected
      state="NOT_AVAILABLE"
      arrived={null}
      onSave={no}
      onDone={no}
      onBack={no}
    />
  )),
  "a4-bring-back": s("A4-More", () => (
    <collect.BringBack
      number="4821709364412"
      cancelledAt="14:10"
      takenAt="14:16"
      takeTo="Njeri Fabrics, Thika"
      reference="YFVY NUQ3"
      onReturn={no}
    />
  )),
  "a4-returned": s(
    "new",
    () => (
      <collect.Collected
        parcel={{ number: "4821709364412", goesTo: null, by: null }}
        at="14:16"
        answer="WAITING"
        isReturn
        onNext={no}
        onDone={no}
      />
    ),
    SAVED,
  ),

  "a5-door": s("FIX-A5-Arrive-AskAndScan", () => <door.AtDoor {...doorway} />),
  "a5-door-pay": s("A5-ArrivePay", () => (
    <door.AtDoor {...doorway} delivery={toBrian} pay={brian.payToSeller} isPaid={false} />
  )),
  "a5-door-scanned": s("new", () => <door.AtDoor {...doorway} isScanned />),
  "a5-door-unknown": s("new", () => <door.AtDoor {...doorway} delivery={nobody} />),
  "a5-scan-right": s("FIX-A5-Scan-Match", () => <scan.RightParcel {...inHand} />),
  "a5-look-pay": s("PB7-Look", () => <scan.RightParcel {...inHand} delivery={toBrian} mustPay />),
  "a5-look-sealed": s("new", () => <scan.RightParcel {...inHand} isSealed />),
  "a5-look-unknown": s("new", () => <scan.RightParcel {...inHand} isSealed={null} />),
  "a5-scan-wrong": s("FIX-A5-Scan-WrongParcel", () => (
    <scan.WrongParcel scanned="4821664055237" wanted="4820552831074" onAgain={no} onNotInBag={no} />
  )),
  "a5-digits": s("A5-Digits", () => <door.TypeProof {...proof} start="447" />),
  "a5-code": s("A5-Code", () => <door.TypeProof {...proof} step="CODE" start="482915" />),
  "a5-checking": s("S5-States", () => (
    <door.TypeProof {...proof} step="CODE" start="482915" isChecking />
  )),
  "a5-last-try": s("S5-States", () => <door.TypeProof {...proof} triesLeft={1} />),
  "a5-not-matched": s("A5-Wrong", () => (
    <door.NotMatched triesLeft={3} onAgain={no} onNoCode={no} />
  )),
  "a5-locked": s("A5-Locked", () => keep({ kind: "LOCKED" })),
  "a5-expired": s("A5-Codes", () => keep({ kind: "EXPIRED" })),
  "a5-not-yet": s("new", () => keep({ kind: "NOT_YET", fromMs: at(18) })),
  "a5-used": s("A5-Codes", () => keep({ kind: "USED", atMs: at(11, 40) })),
  "a5-no-check": s(
    "FIX-A5-NoCheck-NoWalking",
    () => keep({ kind: "NO_CHECK", isOnline: false }),
    OFFLINE,
  ),
  "a5-no-check-online": s("new", () => keep({ kind: "NO_CHECK", isOnline: true })),
  "a5-not-saved": s("A5-After", () => keep({ kind: "NOT_SAVED", isFull: true })),
  "a5-not-saved-other": s("new", () => keep({ kind: "NOT_SAVED", isFull: false })),
  "a5-not-active": s("new", () => keep({ kind: "NOT_ACTIVE" })),
  "a5-fee": s("A5-Codes", () => keep({ kind: "FEE", reference: "KVC9 4F7Y" })),
  "a5-ended": s("A5-After", () =>
    keep({ kind: "ENDED", takeTo: "Thika hub, by 18:00", atMs: at(13, 40) }),
  ),
  "a5-give": s("FIX-A5-Right-GiveFirst", () => (
    <door.GiveIt
      delivery={toPeter}
      atMs={at(14, 6)}
      answer="CONFIRMED"
      onGave={no}
      onStillHere={no}
    />
  )),
  "a5-give-saved": s(
    "A5-Offline",
    () => (
      <door.GiveIt
        delivery={toPeter}
        atMs={at(14, 6)}
        answer="WAITING"
        onGave={no}
        onStillHere={no}
      />
    ),
    OFFLINE,
  ),
  "a5-after-break": s(
    "FIX-A5-Right-AfterABreak",
    () => <door.WasItGiven delivery={toPeter} atMs={at(14, 6)} onGave={no} onStillHere={no} />,
    OFFLINE,
  ),
  "a5-still": s(
    "FIX-A5-Right-StillWithMe",
    () => (
      <door.StillWithMe
        delivery={toPeter}
        codeAtMs={at(14, 6)}
        saidAtMs={at(14, 9)}
        onGave={no}
        onBack={no}
      />
    ),
    SAVED,
  ),
  "a5-given": s("A5-Right", () => (
    <door.Given
      delivery={toPeter}
      takenAtMs={at(11, 5)}
      gaveAtMs={at(14, 7)}
      answer="CONFIRMED"
      onNext={no}
    />
  )),
  "a5-given-refused": s("new", () => (
    <door.Given
      delivery={toPeter}
      takenAtMs={at(11, 5)}
      gaveAtMs={at(14, 7)}
      answer="REFUSED"
      onNext={no}
    />
  )),
  "a5-given-heard": s("new", () => (
    <door.Given
      delivery={toPeter}
      takenAtMs={at(11, 5)}
      gaveAtMs={at(14, 7)}
      answer="UNCONFIRMED"
      onNext={no}
    />
  )),
  "a5-given-saved": s(
    "A5-Offline",
    () => (
      <door.Given
        delivery={toPeter}
        takenAtMs={at(11, 5)}
        gaveAtMs={at(14, 7)}
        answer="WAITING"
        onNext={no}
      />
    ),
    OFFLINE,
  ),
  "a5-else-no-number": s("new", () => (
    <door.SomeoneElse
      delivery={toBrian}
      onHasCode={no}
      onCall={null}
      onCallSupport={no}
      onNotHere={no}
      onDied={no}
      onKeep={no}
      onBack={no}
    />
  )),
  "a5-else": s("FIX-A5-NotThem-CallFromApp", () => (
    <door.SomeoneElse
      delivery={toBrian}
      onHasCode={no}
      onCallSupport={no}
      onCall={no}
      onNotHere={no}
      onDied={no}
      onKeep={no}
      onBack={no}
    />
  )),
  "a5-died": s("new", () => <door.PersonDied onKeep={no} onBack={no} />),
  "a5-no-code": s("A5-NoCode", () => (
    <door.NoCode state="READY" onResend={no} onHasIt={no} onBack={no} />
  )),
  "a5-no-code-cannot": s("new", () => (
    <door.NoCode state="NOT_AVAILABLE" onResend={no} onHasIt={no} onBack={no} />
  )),
  "a5-no-code-sent": s("new", () => (
    <door.NoCode state="SENT" onResend={no} onHasIt={no} onBack={no} />
  )),

  "a5b-not-yet": s(
    "FIX-A5-ArrivePay-DoNotPayYet",
    () => (
      <pay.DoNotPayYet
        person="Brian Mutua"
        onLook={no}
        onKeep={no}
        onPaidAlready={no}
        onBack={no}
      />
    ),
    OFFLINE,
  ),
  "a5b-pochi": s("new", () => (
    <pay.ShowTill
      person="Brian Mutua"
      pay={POCHI}
      onSaysPaid={no}
      onNotSame={no}
      onWillNot={no}
      onBack={no}
    />
  )),
  "a5b-till": s("FIX-A5B-Tell-SameAsSms", () => (
    <pay.ShowTill
      person="Brian Mutua"
      pay={TILL}
      onSaysPaid={no}
      onNotSame={no}
      onWillNot={no}
      onBack={no}
    />
  )),
  "a5b-not-same": s("new", () => <pay.TillNotSame onKeep={no} onBack={no} />),
  "a5b-wait": s("A5B-Wait", () => <pay.WaitForSeller {...wait} waitedMs={4 * MINUTE} />),
  "a5b-wait-offline": s(
    "A5B-NoNet",
    () => <pay.WaitForSeller {...wait} waitedMs={4 * MINUTE} isOnline={false} />,
    OFFLINE,
  ),
  "a5b-fifteen": s("A5B-Fifteen", () => <pay.WaitForSeller {...wait} waitedMs={15 * MINUTE} />),
  "a5b-not-seen": s("A5B-NotSeen", () => (
    <pay.WaitForSeller {...wait} waitedMs={7 * MINUTE} answer="NOT_SEEN" />
  )),
  "a5b-confirmed": s("A5B-Confirmed", () => (
    <pay.SellerAnswered how="CONFIRMED" atMs={at(14, 11)} onNext={no} />
  )),
  "a5b-let-go": s("A5B-Others", () => (
    <pay.SellerAnswered how="LET_GO" atMs={at(14, 11)} onNext={no} />
  )),
  "a5b-answered": s("new", () => (
    <pay.SellerAnswered how="ANSWERED" atMs={at(14, 11)} onNext={no} />
  )),
  "a5b-answered-in-hand": s("new", () => (
    <pay.SellerAnswered how="ANSWERED" isInHand atMs={at(14, 11)} onNext={no} />
  )),
  "a5b-left": s(
    "A5B-Left",
    () => <pay.LeftUnpaid delivery={toBrian} answer="WAITING" onNext={no} />,
    SAVED,
  ),
  "a5b-will-not": s("A5B-Others", () => (
    <pay.WillNotPay onNoMoney={no} onRefuses={no} onThoughtPaid={no} onBack={no} />
  )),

  "a6-why": s("A6-Reason", () => (
    <not.WhyNot visit={visit} onNobody={no} onReason={no} onBack={no} />
  )),
  "a6-wait": s("FIX-A6-Wait-NotSafe", () => (
    <not.NobodyAnswers {...nobodyHome} visit={visit} waitedMs={320_000} />
  )),
  "a6-wait-no-number": s("new", () => (
    <not.NobodyAnswers {...nobodyHome} canCall={false} visit={quiet} waitedMs={320_000} />
  )),
  "a6-ready-no-number": s("new", () => (
    <not.NobodyAnswers
      {...nobodyHome}
      canCall={false}
      visit={{ ...quiet, position: null }}
      waitedMs={544_000}
    />
  )),
  "a6-left-early": s("new", () => (
    <not.StillHaveIt
      delivery={toBrian}
      leftEarly="RAIN"
      answer="WAITING"
      takeTo={null}
      onNext={no}
    />
  )),
  "a6-check-ordered": s("new", () => (
    <not.CheckAttempt
      {...attempt}
      reason="REFUSED"
      refused={{ said: "ordered", how: "MET" }}
      visit={quiet}
    />
  )),
  "a6-ready": s("A6-Ready", () => (
    <not.NobodyAnswers {...nobodyHome} visit={waited} waitedMs={544_000} />
  )),
  "a6-early": s("FIX-A6-Early-NotSafe", () => (
    <not.LeaveEarly visit={visit} waitedMs={5 * MINUTE} start="RAIN" onLeave={no} onStay={no} />
  )),
  "pay-untold": s("new", () => (
    <pay.DoNotPayYet
      isUntold
      person="Peter Kiprono"
      onLook={no}
      onKeep={no}
      onPaidAlready={no}
      onBack={no}
    />
  )),
  "a6-early-told": s("new", () => (
    <not.LeaveEarly
      isTold
      visit={visit}
      waitedMs={5 * MINUTE}
      start="LATE"
      onLeave={no}
      onStay={no}
    />
  )),
  "a6-left-told": s("new", () => (
    <not.StillHaveIt
      isTold
      answer="CONFIRMED"
      leftEarly="LATE"
      delivery={toBrian}
      takeTo={null}
      onNext={no}
    />
  )),
  "a6-refused": s("A6-Refused", () => <not.TheyRefuse onNext={no} onBack={no} />),
  "a6-check": s("A6-Check", () => (
    <not.CheckAttempt {...attempt} reason="NOT_ANSWERING" visit={waited} />
  )),
  "a6-check-gaps": s(
    "A6-Gaps",
    () => (
      <not.CheckAttempt
        {...attempt}
        reason="CLOSED"
        visit={{ ...visit, position: null, calls: [] }}
      />
    ),
    OFFLINE,
  ),
  "a6-check-full": s("new", () => (
    <not.CheckAttempt {...attempt} problem="FULL" reason="CLOSED" visit={visit} />
  )),
  "a6-check-stopped": s("new", () => (
    <not.CheckAttempt {...attempt} problem="STOPPED" reason="CLOSED" visit={null} />
  )),
  "a6-saved": s(
    "A6-Next",
    () => (
      <not.StillHaveIt
        delivery={toBrian}
        answer="WAITING"
        takeTo={{ name: "Thika hub", by: "18:00" }}
        onNext={no}
      />
    ),
    SAVED,
  ),
  "a6-saved-unknown": s("new", () => (
    <not.StillHaveIt delivery={toBrian} answer="CONFIRMED" takeTo={null} onNext={no} />
  )),
  "a6-unsafe": s("A6-Unsafe", () => (
    <not.LeaveNow
      atMs={at(14, 3)}
      isSaved
      told="NOBODY"
      isRecordSent
      onSafe={no}
      onSaveAgain={no}
      onEmergency={no}
    />
  )),
  "a6-unsafe-told": s("new", () => (
    <not.LeaveNow
      atMs={at(14, 3)}
      isSaved
      told="TOLD"
      isRecordSent
      onSafe={no}
      onSaveAgain={no}
      onEmergency={no}
    />
  )),
  "a6-unsafe-not-saved": s("new", () => (
    <not.LeaveNow
      atMs={at(14, 3)}
      isSaved={false}
      told="NO_NETWORK"
      isRecordSent={false}
      onSafe={no}
      onSaveAgain={no}
      onEmergency={no}
    />
  )),
  "a6-photo": s("A6-Photo", () => <not.PlacePhoto onTake={no} onSkip={no} />),

  "b1-mine": s("B1-List", () => <jobs.JobList work={work} onOpen={no} onOffer={no} onRetry={no} />),
  "b1-offers": s("B1-List", () => (
    <jobs.JobList work={work} start="OFFERS" onOpen={no} onOffer={no} onRetry={no} />
  )),
  "b1-none": s("B1-States", () => (
    <jobs.JobList
      work={answered({ jobs: [], offers: [], blocked: null }, NOW)}
      start="OFFERS"
      onOpen={no}
      onOffer={no}
      onRetry={no}
    />
  )),
  "b1-not-available": s("new", () => (
    <jobs.JobList work={NOT_AVAILABLE} onOpen={no} onOffer={no} onRetry={no} />
  )),
  "b1-error": s("B1-More", () => (
    <jobs.JobList
      work={{ state: "FAILED", reference: "VAAA MKJV" }}
      onOpen={no}
      onOffer={no}
      onRetry={no}
    />
  )),
  "b1-blocked": s("B1-More", () => (
    <jobs.JobList
      work={answered(
        { jobs: [brian], offers: [], blocked: { paper: "Insurance", sinceMs: at(-40) } },
        NOW,
      )}
      onOpen={no}
      onOffer={no}
      onRetry={no}
    />
  )),
  "b1-offer": s("FIX-B1-Offer-EveryEnding", () => <jobs.OneOffer {...oneOffer} state="OPEN" />),
  "b1-given": s("B1-States", () => (
    <jobs.OneOffer {...oneOffer} offer={{ ...offer, pay: null, isGiven: true }} state="OPEN" />
  )),
  "b1-yours": s("B1-Taken", () => <jobs.OneOffer {...oneOffer} state="YOURS" />),
  "b1-taken": s("B1-States", () => <jobs.OneOffer {...oneOffer} state="TAKEN" />),
  "b1-late": s("B1-States", () => <jobs.OneOffer {...oneOffer} state="TOO_LATE" />),
  "b1-unknown": s("B1-More", () => <jobs.OneOffer {...oneOffer} state="UNKNOWN" />),
  "b1-offline": s("B1-States", () => <jobs.OneOffer {...oneOffer} state="NO_NETWORK" />, OFFLINE),
  "b1-riding": s("B1-Riding", () => (
    <jobs.NextStop job={brian} waitingOffers={1} onArrived={no} onBack={no} />
  )),
  "b1-give-back": s("B1-More", () => <jobs.GiveJobBack holdsParcel onGiveBack={no} onBack={no} />),
  "b2-deliver": s("B2-Detail", () => <jobs.JobDetail {...detail} />),
  "b2-collect": s("B2-Collect", () => <jobs.JobDetail {...detail} job={njeri} />),
  "b2-no-pin": s("B2-States", () => <jobs.JobDetail {...detail} job={peter} />),
  "b2-offline": s(
    "B2-States",
    () => <jobs.JobDetail {...detail} isOnline={false} asOfMs={at(13, 32)} />,
    OFFLINE,
  ),
  "b2-moved": s("FIX-B2-Changed-TheyAreHere", () => (
    <jobs.JobDetail
      {...detail}
      job={{
        ...brian,
        change: {
          kind: "MOVED",
          atMs: at(13, 20),
          to: { name: "Mama Njeri Shop", directions: null, pin: null, opensAtMs: null },
        },
      }}
    />
  )),
  "b2-cancelled": s("B2-States", () => (
    <jobs.JobDetail
      {...detail}
      job={{ ...brian, change: { kind: "CANCELLED", atMs: at(13, 40), takeTo: "Thika hub" } }}
    />
  )),
  "b2-call": s("B2-States", () => (
    <jobs.CallHidden name="Brian" number="SUPPORT" onCall={no} onBack={no} />
  )),
  "b2-call-hidden": s("B2-Detail", () => (
    <jobs.CallHidden name="Brian" number="HIDDEN" onCall={no} onBack={no} />
  )),
  "b3-here": s("B3-Here", () => (
    <jobs.Here isFar={false} job={brian} visit={visit} opensAtMs={null} onStart={no} onUndo={no} />
  )),
  "b3-no-position": s(
    "B3-States",
    () => (
      <jobs.Here
        isFar={false}
        job={brian}
        visit={{ ...visit, position: null, distanceM: null }}
        opensAtMs={null}
        onStart={no}
        onUndo={no}
      />
    ),
    OFFLINE,
  ),
  "b3-far": s("B3-States", () => (
    <jobs.Here
      isFar
      job={brian}
      visit={{ ...visit, distanceM: 1_800 }}
      opensAtMs={null}
      onStart={no}
      onUndo={no}
    />
  )),
  "b3-early": s("B3-States", () => (
    <jobs.Here
      isFar={false}
      job={njeri}
      visit={visit}
      opensAtMs={at(15)}
      onStart={no}
      onUndo={no}
    />
  )),

  "s3-waiting": s(
    "S3-Sync",
    () => <records.Records {...list} status={waiting(3)} isOnline waiting={lines.slice(0, 3)} />,
    { status: waiting(3) },
  ),
  "s3-sent": s("S3-Sent", () => <records.Records {...list} status={WELL} isOnline waiting={[]} />),
  "s3-first": s(
    "new",
    () => <records.Records {...list} status={{ ...WELL, lastSync: null }} isOnline waiting={[]} />,
    { status: { ...WELL, lastSync: null } },
  ),
  "s3-long": s(
    "S3-Long",
    () => <records.Records {...list} status={old} isOnline waiting={lines.slice(0, 3)} />,
    { status: old },
  ),
  "s3-sending": s(
    "S3-More",
    () => (
      <records.Records
        {...list}
        status={{ ...waiting(3), syncing: true }}
        isOnline
        waiting={lines.slice(0, 3)}
      />
    ),
    { status: { ...waiting(3), syncing: true } },
  ),
  "s3-offline": s(
    "S3-More",
    () => (
      <records.Records
        {...list}
        status={OFFLINE.status}
        isOnline={false}
        waiting={lines.slice(0, 1)}
      />
    ),
    OFFLINE,
  ),
  "s3-no-answer": s(
    "new",
    () => (
      <records.Records
        {...list}
        status={{ ...waiting(3), lastSync: { outcome: "NO_ANSWER", atMs: NOW } }}
        isOnline
        waiting={lines.slice(0, 3)}
      />
    ),
    { status: { ...waiting(3), lastSync: { outcome: "NO_ANSWER", atMs: NOW } } },
  ),
  "s3-refused": s(
    "new",
    () => (
      <records.Records
        {...list}
        status={{ ...waiting(3), lastSync: { outcome: "REFUSED", atMs: NOW } }}
        isOnline
        waiting={lines.slice(0, 3)}
      />
    ),
    { status: { ...waiting(3), lastSync: { outcome: "REFUSED", atMs: NOW } } },
  ),
  "s3-clock": s(
    "FIX-S3-Clock-FixFirst",
    () => <records.WrongClock offsetMs={3 * HOUR} onSettings={no} onGoOn={no} onBack={no} />,
    { status: { ...waiting(3), clockOffsetMs: 3 * HOUR } },
  ),
  "s3-clock-behind": s(
    "S3-More",
    () => <records.WrongClock offsetMs={-26 * HOUR} onSettings={no} onGoOn={no} onBack={no} />,
    { status: { ...waiting(1), clockOffsetMs: -26 * HOUR } },
  ),
  "s3-left": s(
    "new",
    () => (
      <records.Records
        {...list}
        status={{ ...WELL, leftCount: 12 }}
        isOnline
        waiting={[]}
        handIn="NOT_AVAILABLE"
      />
    ),
    { status: { ...WELL, leftCount: 12 } },
  ),
  "s3-stop": s(
    "S3-Stop",
    () => <records.Stopped why="COPY" deviceId="583f4714-2324-44b1-94ae-7e53d383d769" unsent={2} />,
    { status: { ...waiting(2), stopped: "SERVER_KNOWS_MORE" } },
  ),
  "s3-revoked": s(
    "S2-RiderStates",
    () => (
      <records.Stopped why="REVOKED" deviceId="583f4714-2324-44b1-94ae-7e53d383d769" unsent={0} />
    ),
    { status: { ...WELL, stopped: "REVOKED" } },
  ),
  "s3-damaged": s(
    "new",
    () => (
      <records.Stopped why="DAMAGED" deviceId="583f4714-2324-44b1-94ae-7e53d383d769" unsent={1} />
    ),
    { status: { ...waiting(1), log: { state: "DAMAGED", damage: "EVENT_ALTERED", sequence: 4 } } },
  ),
  "s7-record": s("S7-Record", () => (
    <records.MyRecord lines={lines} hasOlder asOfMs={NOW} onOpen={no} onOlder={no} onBack={no} />
  )),
  "s7-mine": s("S7-Record", () => (
    <records.MyRecord
      lines={lines}
      start="MINE"
      hasOlder={false}
      asOfMs={NOW}
      onOpen={no}
      onOlder={no}
      onBack={no}
    />
  )),
  "s7-none": s("S7-Why", () => (
    <records.MyRecord
      lines={[]}
      hasOlder={false}
      asOfMs={null}
      onOpen={no}
      onOlder={no}
      onBack={no}
    />
  )),
  "s7-refused": s("S7-Refused", () => (
    <records.OneRecord
      {...oneRecord}
      line={line(3, "HANDOVER", "REFUSED", { reason: "NOT_HOLDER" })}
    />
  )),
  "s7-refused-time": s("S3-NoTime", () => (
    <records.OneRecord
      {...oneRecord}
      line={line(3, "HANDOVER", "REFUSED", { reason: "BAD_TIME" })}
    />
  )),
  "s7-refused-unknown": s("new", () => (
    <records.OneRecord
      {...oneRecord}
      line={line(3, "HANDOVER", "REFUSED", { reason: "SOMETHING_NEW" as never })}
    />
  )),
  "s7-one": s("new", () => <records.OneRecord {...oneRecord} line={line(1, "COLLECT", "SENT")} />),
  "s7-side": s("S7-Side", () => <records.MySide state="ASK" onSend={no} onBack={no} />),
  "s7-side-cannot": s("new", () => (
    <records.MySide state="NOT_AVAILABLE" onSend={no} onBack={no} />
  )),
  "s7-side-sent": s("S7-Side", () => <records.MySide state="SENT" onSend={no} onBack={no} />),

  "s8-notices": s("S8-Notifications", () => (
    <me.Notices notices={answered(notices, NOW)} onOpen={no} onRetry={no} onBack={no} />
  )),
  "s8-notices-none": s("S8-States", () => (
    <me.Notices notices={answered([], NOW)} onOpen={no} onRetry={no} onBack={no} />
  )),
  "s8-notices-cannot": s("new", () => (
    <me.Notices notices={NOT_AVAILABLE} onOpen={no} onRetry={no} onBack={no} />
  )),
  "s8-settings": s("S8-Settings", () => (
    <me.Settings
      preferences={{ language: "en", sound: true, vibration: false }}
      version="0.0.0"
      onChange={no}
      onWhatWeRecord={no}
      onSignOut={no}
      onBack={no}
    />
  )),
  "s8-sign-out-waiting": s(
    "S8-SignOut",
    () => <me.SignOut waiting={3} held={2} onSend={no} onSignOut={no} onStay={no} />,
    OFFLINE,
  ),
  "s8-sign-out": s("S8-States", () => (
    <me.SignOut waiting={0} held={0} onSend={no} onSignOut={no} onStay={no} />
  )),
  "s8-sign-out-holding": s("S8-States", () => (
    <me.SignOut waiting={0} held={2} onSend={no} onSignOut={no} onStay={no} />
  )),
  "e0-more": s("E0-More", () => (
    <me.More name={RIDER.name} worksFor={RIDER.worksFor} shiftSince={at(7, 58)} onOpen={no} />
  )),
  "v1-visits": s("new", () => <MyVisits {...myVisits} />),
  "v1-none": s("new", () => <MyVisits {...myVisits} visits={answered([], NOW)} />),
  "v1-not-sent": s("new", () => <MyVisits {...myVisits} waiting={2} />, { status: waiting(2) }),
  "v1-older-server": s("new", () => <MyVisits {...myVisits} visits={NOT_AVAILABLE} />),
  "v1-offline": s(
    "new",
    () => <MyVisits {...myVisits} visits={{ state: "NO_NETWORK" }} />,
    OFFLINE,
  ),
  ...Object.fromEntries(
    keptVisits.map((visit) => [
      `v2-${visit.id}`,
      s("new", () => (
        <OneVisit
          visit={visit}
          number={visit.paidWith === null ? toPeter.number : null}
          terms={VISIT_RULES}
          onCounted={visit.paidWith === null ? null : no}
          onBack={no}
        />
      )),
    ]),
  ),
  "e0-soon": s("new", () => (
    <jobs.NotAvailable
      title="Earnings"
      line="This part is not in the app yet. Ask support or your carrier."
      onBack={no}
    />
  )),
  "e1-start": s("E1-Start", () => (
    <me.MyShift {...myShift} time={{ startedAtMs: null, breakSinceMs: null }} />
  )),
  "e1-start-local": s("new", () => (
    <me.MyShift
      {...myShift}
      server={NOT_AVAILABLE}
      position="REFUSED"
      time={{ startedAtMs: null, breakSinceMs: null }}
    />
  )),
  "e1-now": s("E1-Now", () => (
    <me.MyShift {...myShift} time={{ startedAtMs: at(7, 58), breakSinceMs: null }} />
  )),
  "e1-break": s("new", () => (
    <me.MyShift
      {...myShift}
      server={NOT_AVAILABLE}
      time={{ startedAtMs: at(7, 58), breakSinceMs: at(14) }}
    />
  )),
  "e1-still-working": s("FIX-E1-Now-StillWorking", () => (
    <me.MyShift {...myShift} isLongPastEnd time={{ startedAtMs: at(1), breakSinceMs: null }} />
  )),
  "e1-elsewhere": s("E1-States", () => (
    <me.MyShift
      {...myShift}
      server={answered({ ...shift, state: "ELSEWHERE" }, NOW)}
      time={{ startedAtMs: null, breakSinceMs: null }}
    />
  )),
  "e1-end": s(
    "FIX-E1-End-CallTheShop",
    () => (
      <me.EndDay
        held={[held(toBrian, {}, { lastTry: { atMs: at(14, 2), reason: "CLOSED" } })]}
        unconfirmed={[given]}
        waiting={1}
        onEnd={no}
        onHandIn={no}
        onBack={no}
      />
    ),
    SAVED,
  ),
  "e1-end-nothing": s("E1-States", () => (
    <me.EndDay held={[]} unconfirmed={[]} waiting={0} onEnd={no} onHandIn={no} onBack={no} />
  )),
  "e1-ended": s("E1-Ended", () => (
    <me.DayEnded
      workedMs={9 * HOUR + 14 * MINUTE}
      atMs={at(17, 12)}
      held={0}
      unconfirmed={0}
      waiting={0}
      onDone={no}
    />
  )),
  "e1-ended-saved": s(
    "E1-States",
    () => (
      <me.DayEnded
        workedMs={9 * HOUR}
        atMs={at(17, 12)}
        held={1}
        unconfirmed={1}
        waiting={3}
        onDone={no}
      />
    ),
    OFFLINE,
  ),
  help: s("FIX-D1-Help-First", () => (
    <me.Help kind={null} held={bag} onKind={no} on999={no} onBack={no} />
  )),
  "help-accident": s("D1-States", () => (
    <me.Help kind="ACCIDENT" held={bag} onKind={no} on999={no} onBack={no} />
  )),
  "help-robbed": s("FIX-D1-Help-Robbed", () => (
    <me.Help kind="ROBBED" held={bag} onKind={no} on999={no} onBack={no} />
  )),
  "help-police": s("new", () => (
    <me.Help kind="POLICE" held={bag} onKind={no} on999={no} onBack={no} />
  )),
  "help-ill": s("new", () => <me.Help kind="ILL" held={[]} onKind={no} on999={no} onBack={no} />),
  "help-breakdown": s("new", () => (
    <me.Help kind="BREAKDOWN" held={bag} onKind={no} on999={no} onBack={no} />
  )),
  "trip-today": s("new", () => (
    <home.Today
      {...today}
      nextJobId={null}
      trips={
        <>
          <trip.TripNewsList
            news={[
              { kind: "ADDED", trip: seenTrip(3) },
              { kind: "CHANGED", trip: seenTrip(2), more: 2, fewer: 1 },
              { kind: "CANCELLED", trip: seenTrip(1), inBag: 2 },
            ]}
            onSeen={no}
          />
          <trip.TripsToday {...tripDay} leftOver={0} onTrip={no} onHub={no} />
        </>
      }
    />
  )),
  "trip-today-hub": s("new", () => (
    <home.Today
      {...today}
      nextJobId={null}
      trips={<trip.TripsToday {...tripDay} current={null} leftOver={1} onTrip={no} onHub={no} />}
    />
  )),
  "trip-list": s("new", () => (
    <jobs.JobList
      work={answered({ jobs: [brian, peter], offers: [], blocked: null }, NOW)}
      trips={<trip.TripList trips={tripDay.trips} onTrip={no} />}
      onOpen={no}
      onOffer={no}
      onRetry={no}
    />
  )),
  "trip-now": s("new", () => (
    <trip.OneTrip {...oneTrip} trip={tripDay.trips[0] as TripNow} current={null} />
  )),
  "trip-next": s("new", () => <trip.OneTrip {...oneTrip} trip={tripDay.trips[1] as TripNow} />),
  "trip-too-much": s("new", () => (
    <trip.OneTrip
      {...oneTrip}
      trip={{ ...(tripDay.trips[1] as TripNow), fit: "TOO_MUCH" }}
      current={null}
    />
  )),
  "hub-left-over": s("new", () => (
    <trip.BackAtHub {...hub} leftOver={[{ parcelId: "p", number: "4821664055237" }]} />
  )),
  "hub-load": s("new", () => <trip.BackAtHub {...hub} />),
  "hub-load-unknown": s("new", () => (
    <trip.BackAtHub {...hub} next={{ ...(tripDay.trips[1] as TripNow), fit: null }} />
  )),
  "hub-nothing": s("new", () => <trip.BackAtHub {...hub} next={null} />),
  "hub-loaded": s("new", () => (
    <hand.TookThem
      side="RIDER"
      from="Thika hub"
      parcels={COMING.slice(0, 2)}
      square={squareOf({ step: "TAKEN" })}
      answer="CONFIRMED"
      footer={null}
    >
      <trip.LoadedTrip trip={2} missing={COMING.slice(2)} others={COMING.slice(0, 1)} />
    </hand.TookThem>
  )),
  "e1-trip-not-started": s("new", () => (
    <me.EndDay {...ending} trips={<trip.TripsNotStarted trips={1} state="ASK" onGive={no} />} />
  )),
  "e1-trip-nobody": s("new", () => (
    <me.EndDay {...ending} trips={<trip.TripsNotStarted trips={1} state="NOBODY" onGive={no} />} />
  )),
  "after-door": s("D2-What", () => (
    <out.WhatIsWrong
      number={toPeter.number}
      isTooLate={false}
      onTakeBack={null}
      onTheyKeep={no}
      onBack={no}
    />
  )),
  "known-back": s("new", () => (
    <scan.KnownParcel
      delivery={toPeter}
      state="CAME_BACK"
      since="14:12"
      onMain={no}
      onCouldNot={no}
      onBack={no}
    />
  )),
  "dead-rider": s("PC3-Dead", () => <paper.DeadPhone side="RIDER" onCopy={no} onBack={no} />),
  ...forShop(shopStates),
};

/** The same frame as on a shop's phone: its words, its tabs and who is on duty. */
function forShop(given: typeof shopStates): Readonly<Record<string, State>> {
  return Object.fromEntries(
    Object.entries(given).map(([id, state]) => [id, { ...state, isShop: true }]),
  );
}
