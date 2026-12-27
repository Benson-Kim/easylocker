import { makeVerifier } from "@easylocker/rules";

import { fromHex, nobleHmacSha256, signerOf } from "../../src/offline/crypto";
import { InstantTimer, seedOf } from "../../src/offline/testing/fakes";
import { DEVICE_ID, REGISTRATION, TestPhone } from "../../src/offline/testing/phone";
import { FakeServer } from "../../src/offline/testing/server";
import { type GrantRecord, signGrantBatch } from "../../src/offline/wire/grantBatch";
import { NO_CIRCUMSTANCES, type Position } from "../../src/offline/wire/payloads";
import type { Battery, Feeling, Permission, Phone } from "../../src/phone/ports";
import type { Environment } from "../../src/rider/Root";
import { NOTICE_VERSION } from "../../src/rider/preferences";
import { AppRecords } from "../../src/work/appRecords";
import type { ServerWork } from "../../src/work/ports";
import { at, NOW, RIDER, sampleServer } from "./work";

export const DIGITS = "4471";
export const CODE = "482915";
const HERE: Position = { lat_e7: -10_333_300, lon_e7: 370_693_000, accuracy_m: 12 };
const PLATFORM = signerOf("ed25519", seedOf(8));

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
  isFollowing = false;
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
    startShift: async () => (this.isFollowing = true),
    endShift: async () => {
      this.isFollowing = false;
    },
    read: async () => this.here,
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

export interface World {
  readonly device: TestPhone;
  readonly phone: SamplePhone;
  readonly sync: FakeServer;
  readonly environment: Environment;
  readonly arm: (purpose: "COLLECT" | "HANDOVER" | "RETURN", parcelId: string) => Promise<void>;
  readonly restarted: () => Environment;
}

const ME = { kind: "RIDER", id: RIDER.id } as const;
const SELLER = { kind: "SELLER", id: "seller-1" } as const;

/** A paired phone in the middle of a day: two parcels to deliver and one to collect. */
export async function sampleWorld(
  options: {
    readonly server?: ServerWork;
    readonly hasRead?: boolean;
    readonly holds?: readonly string[];
  } = {},
): Promise<World> {
  const device = await TestPhone.paired();
  const phone = new SamplePhone();
  const sync = new FakeServer();
  device.transport = sync;
  device.clock.now = NOW;
  let grants = 0;
  let batches = 0;

  const grantOf = async (
    purpose: GrantRecord["purpose"],
    parcelId: string,
  ): Promise<GrantRecord> => {
    grants += 1;
    const grantId = `00000000-0000-4000-8000-${String(grants).padStart(12, "0")}`;
    const terms = { grantId, notBeforeMs: at(0), expiresAtMs: at(72), attemptLimit: 5 };
    const entry = { code: CODE, phoneSuffix: purpose === "HANDOVER" ? DIGITS : null };
    const [from, to] = {
      COLLECT: [SELLER, ME],
      RETURN: [ME, SELLER],
      HANDOVER: [ME, { kind: "RECIPIENT", id: parcelId }],
    }[purpose as "COLLECT"] as [GrantRecord["from_holder"], GrantRecord["to_holder"]];
    const key = fromHex(REGISTRATION.verifierKey);
    return {
      grant_id: grantId,
      verifier: await makeVerifier(key, terms, entry, nobleHmacSha256),
      purpose,
      not_before_ms: terms.notBeforeMs,
      expires_at_ms: terms.expiresAtMs,
      attempt_limit: terms.attemptLimit,
      parcel_id: parcelId,
      leg_id: `leg-${parcelId}`,
      handover_id: `handover-${grants}`,
      from_holder: from,
      to_holder: to,
      compartment_id: null,
    };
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
        from_holder: { kind: "LOCATION", id: "hub-1" },
        to_holder: ME,
        handover_id: `took-${parcelId}`,
        grant_id: null,
      },
    });
  }
  device.clock.now = NOW;
  await arm("HANDOVER", "p-peter");
  await arm("COLLECT", "p-dress");
  await core.sync();
  await device.keys.write("rider", JSON.stringify(RIDER));
  await device.keys.write("phone_owner", RIDER.id);
  await device.keys.write("session", JSON.stringify({ token: "sample", expiresAtMs: at(9_000) }));

  const server = options.server ?? sampleServer(() => device.clock.nowMs());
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
    fetch: async () => new Response("{}", { status: 404 }),
    server,
    version: "0.0.0",
    supportNumber: "0700 000 000",
    transport: {
      exchange: (batch, signal) => (phone.isOnline() ? sync.exchange(batch) : offline(signal)),
    },
  });
  return { device, phone, sync, environment: makeEnvironment(), arm, restarted: makeEnvironment };
}

function offline(signal: AbortSignal): Promise<never> {
  void signal;
  return Promise.reject(new Error("no network"));
}
