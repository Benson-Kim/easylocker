import { InstantTimer } from "../../src/offline/testing/fakes";
import { DEVICE_ID, REGISTRATION, TestPhone } from "../../src/offline/testing/phone";
import { knowsNoSuchAddress, says } from "../../src/offline/testing/says";
import { FakeServer } from "../../src/offline/testing/server";
import { signGrantBatch } from "../../src/offline/wire/grantBatch";
import { NO_CIRCUMSTANCES, type Position } from "../../src/offline/wire/payloads";
import type { Battery, Feeling, Permission, Phone } from "../../src/phone/ports";
import type { Environment } from "../../src/app/Root";
import { NOTICE_VERSION } from "../../src/app/preferences";
import type { Person } from "../../src/server/session";
import { AppRecords } from "../../src/work/appRecords";
import type { ServerWork } from "../../src/work/ports";
import { PLATFORM, sampleGrant, type SamplePurpose } from "./grants";
import { KEVIN, placeServer, sampleShopServer, SHOP } from "./shop";
import { at, NOW, RIDER, sampleServer } from "./work";

const HERE: Position = { lat_e7: -10_333_300, lon_e7: 370_693_000, accuracy_m: 12 };

/** A phone made of switches. Nothing here reaches the outside. */
export class SamplePhone implements Phone {
  readonly felt: Feeling[] = [];
  readonly opened: string[] = [];
  readonly guards: boolean[] = [];
  cameraPermission: Permission = "ALLOWED";
  positionPermission: Permission = "ALLOWED";
  /** What the system's own question is answered with. */
  answer: Permission = "ALLOWED";
  here: Position | null = HERE;
  charge: Battery | null = { percent: 80, isCharging: false };
  /** How many stops are being watched just now. More than none between two stops is a fault. */
  watching = 0;
  reads = 0;
  elapsed = 0;
  private online = true;
  private readonly network = new Set<(isOnline: boolean) => void>();
  private readonly front = new Set<() => void>();
  /** Shows a label to whatever scanner is open. */
  show: (text: string) => void = () => undefined;

  readonly Scanner: Phone["Scanner"] = ({ onCode }) => {
    this.show = onCode;
    return null;
  };
  readonly camera = {
    permission: async () => this.cameraPermission,
    ask: async () => (this.cameraPermission = this.answer),
  };
  readonly position = {
    permission: async () => this.positionPermission,
    ask: async () => (this.positionPermission = this.answer),
    watchAtStop: () => {
      this.watching += 1;
      return () => {
        this.watching -= 1;
      };
    },
    read: async () => {
      this.reads += 1;
      return this.here;
    },
  };
  readonly feel = (feeling: Feeling) => void this.felt.push(feeling);
  readonly open = {
    appSettings: async () => void this.opened.push("app settings"),
    clockSettings: async () => void this.opened.push("clock settings"),
    map: async () => void this.opened.push("map"),
    dialler: async (number: string) => void this.opened.push(`dial ${number}`),
  };
  readonly guardScreen = async (isGuarded: boolean) => void this.guards.push(isGuarded);
  readonly battery = async () => this.charge;
  readonly isOnline = () => this.online;
  readonly onNetwork = (changed: (isOnline: boolean) => void) => {
    this.network.add(changed);
    return () => this.network.delete(changed);
  };
  readonly onFront = (cameToFront: () => void) => {
    this.front.add(cameToFront);
    return () => this.front.delete(cameToFront);
  };
  readonly elapsedMs = () => this.elapsed;

  setOnline(isOnline: boolean): void {
    this.online = isOnline;
    for (const listener of [...this.network]) listener(isOnline);
  }

  comeToFront(): void {
    for (const listener of [...this.front]) listener();
  }
}

export { CODE, DIGITS } from "./grants";

export interface World {
  readonly device: TestPhone;
  readonly phone: SamplePhone;
  readonly sync: FakeServer;
  readonly stays: (readonly [string, string])[];
  readonly records: AppRecords;
  readonly environment: Environment;
  readonly arm: (purpose: SamplePurpose, parcelId: string) => Promise<void>;
  readonly restarted: () => Environment;
}

const HUB = { kind: "LOCATION", id: "hub-1" } as const;

const NUMBERS = [
  ["p-peter", "4820552831074"],
  ["p-brian", "4821664055237"],
] as const;

/** A paired phone in the middle of a day: two parcels to deliver and one to collect. */
export async function sampleWorld(
  options: {
    readonly server?: ServerWork;
    readonly hasRead?: boolean;
    /** What the server says it can read. An earlier release says nothing. */
    readonly accepts?: unknown;
    readonly holds?: readonly string[];
    /** A shop's phone instead of a rider's, with these people known to it. The first one serves. */
    readonly shop?: readonly Person[];
    readonly arms?: readonly (readonly [SamplePurpose, string])[];
  } = {},
): Promise<World> {
  const { shop } = options;
  const me = shop
    ? ({ kind: "LOCATION", id: SHOP.id } as const)
    : ({ kind: "RIDER", id: RIDER.id } as const);
  const giver = shop ? ({ kind: "RIDER", id: KEVIN.id } as const) : HUB;
  const device = await TestPhone.paired();
  const phone = new SamplePhone();
  const sync = new FakeServer();
  sync.accepts = options.accepts;
  device.transport = sync;
  device.clock.now = NOW;
  /** What our office stopped. A test changes it. */
  const stays: (readonly [string, string])[] = [];
  let hasStopped = false;
  let grants = 0;
  let batches = 0;

  const grantOf = (purpose: SamplePurpose, parcelId: string) => {
    grants += 1;
    const { verifierKey } = REGISTRATION;
    const window = { fromMs: at(0), untilMs: at(72) };
    return sampleGrant({ number: grants, purpose, parcelId, me, verifierKey, ...window });
  };
  const core = await device.open();
  const arm: World["arm"] = async (purpose, parcelId) => {
    batches += 1;
    const body = {
      device_id: DEVICE_ID,
      batch_sequence: batches,
      arm: [await grantOf(purpose, parcelId)],
      revoke: [],
    };
    await core.grants.accept(await signGrantBatch(body, PLATFORM));
  };

  const records = new AppRecords(device.store);
  if (options.hasRead !== false) {
    await records.write("app_state", "notice", { atMs: at(-400), version: NOTICE_VERSION });
  }
  for (const [index, parcelId] of (options.holds ?? ["p-brian", "p-peter"]).entries()) {
    device.clock.now = at(11, 5 + index);
    await core.record({
      kind: "TRANSFER",
      idempotencyKey: `took ${parcelId}`,
      payload: {
        ...NO_CIRCUMSTANCES,
        parcel_id: parcelId,
        leg_id: null,
        from_holder: giver,
        to_holder: me,
        handover_id: `took-${parcelId}`,
        grant_id: null,
      },
    });
  }
  device.clock.now = NOW;
  const arms = options.arms ?? [
    ["HANDOVER", "p-peter"],
    ["COLLECT", "p-dress"],
  ];
  for (const [purpose, parcelId] of arms) await arm(purpose, parcelId);
  await core.sync();
  const person = shop?.[0] ?? RIDER;
  await device.keys.write("person", JSON.stringify(person));
  if (shop) {
    await device.keys.write("place", JSON.stringify(SHOP));
    await records.write("app_state", "people", { people: shop });
    const duty = { kind: "SERVING", person, sinceMs: at(8, 2), lastActMs: NOW };
    await records.write("app_state", "duty", { duty: shop.length > 0 ? duty : null });
    for (const [parcelId, trackingNumber] of NUMBERS) {
      await records.write("app_parcels", parcelId, { parcelId, trackingNumber });
    }
  } else await device.keys.write("phone_owner", RIDER.id);
  await device.keys.write(
    `session.${person.id}`,
    JSON.stringify({ token: "sample", expiresAtMs: at(9_000) }),
  );

  const server =
    options.server ?? (shop ? sampleShopServer : sampleServer)(() => device.clock.nowMs());
  const makeEnvironment = (): Environment => ({
    phone,
    keys: device.keys,
    signingKeys: device.signingKeys,
    marker: device.marker,
    openStore: async () => ({ state: "OPEN", store: device.store }),
    clock: device.clock,
    timer: new InstantTimer(new Set([20_000, 30_000])),
    random: device.random,
    address: "https://preview.invalid",
    fetch: async (address, request) => {
      if (!phone.isOnline()) throw new TypeError("no network");
      if (String(address).endsWith("/device-grants") && (stays.length > 0 || hasStopped)) {
        hasStopped = true;
        return says("POST /device-grants", {
          batches: [],
          parcels: [],
          must_stay: stays.map(([parcel_id, tracking_number]) => ({ parcel_id, tracking_number })),
        });
      }
      if (String(address).endsWith("/device-outcomes")) {
        const body = new TextDecoder().decode(request?.body as Uint8Array<ArrayBuffer>);
        const asked = JSON.parse(body) as Parameters<FakeServer["tells"]>[0];
        return says("POST /device-outcomes", sync.tells(asked, device.clock.nowMs()));
      }
      return shop ? placeServer(String(address)) : knowsNoSuchAddress();
    },
    server,
    version: "0.0.0",
    supportNumber: "0700 000 000",
    transport: {
      exchange: (batch, signal) => (phone.isOnline() ? sync.exchange(batch) : offline(signal)),
    },
  });
  return {
    device,
    phone,
    sync,
    stays,
    records,
    environment: makeEnvironment(),
    arm,
    restarted: makeEnvironment,
  };
}

function offline(signal: AbortSignal): Promise<never> {
  void signal;
  return Promise.reject(new Error("no network"));
}
