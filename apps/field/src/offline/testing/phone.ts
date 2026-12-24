import { type GrantPurpose, makeVerifier } from "@easylocker/rules";

import { nobleHmacSha256, signerOf, toHex, verifierOf } from "../crypto";
import { OfflineError } from "../errors";
import type { FieldCore } from "../fieldCore";
import { beginPairing, completePairing, type PairingParts, type Registration } from "../pairing";
import type { DurableStore, SigningKeys, SyncTransport } from "../ports";
import type { FieldRecord } from "../recorder";
import { DEFAULT_SETTINGS, type FieldSettings } from "../settings";
import { softwareSigningKeys } from "../softwareSigningKeys";
import { type FieldStart, startField } from "../startField";
import type { DeviceEvent } from "../wire/deviceEvent";
import { eventHash, GENESIS_HASH, isEventSignedBy } from "../wire/deviceEvent";
import { type GrantBatch, type GrantRecord, signGrantBatch } from "../wire/grantBatch";
import { type Movement, NO_CIRCUMSTANCES } from "../wire/payloads";
import {
  CountingRandom,
  FakeClock,
  InstantTimer,
  MemoryKeyStore,
  MemoryTextFile,
  ScriptedTransport,
  seedOf,
} from "./fakes";
import { MemoryDisk, MemoryStore } from "./memoryStore";

export const DEVICE_ID = "11111111-1111-4111-8111-111111111111";
export const GRANT_ID = "3f2b8c1e-5d47-4a90-8b6e-0c1d2e3f4a5b";
export const RIGHT_CODE = { code: "482915", phoneSuffix: "5678" };
export const WRONG_CODE = { code: "000000", phoneSuffix: "5678" };
export const HOUR = 3_600_000;

const VERIFIER_KEY = seedOf(9);
const platform = signerOf("ed25519", seedOf(8));

export const REGISTRATION: Registration = {
  deviceId: DEVICE_ID,
  platformKey: { alg: platform.alg, publicKey: platform.publicKey },
  verifierKey: toHex(VERIFIER_KEY),
};

export const movement: Movement = {
  ...NO_CIRCUMSTANCES,
  parcel_id: "parcel-1",
  leg_id: "leg-1",
  from_holder: { kind: "RIDER", id: "rider-1" },
  to_holder: { kind: "LOCATION", id: "shop-1" },
  handover_id: "handover-1",
  grant_id: null,
};

export function transfer(idempotencyKey: string): FieldRecord<"TRANSFER"> {
  return { kind: "TRANSFER", payload: movement, idempotencyKey };
}

export interface GrantOptions {
  readonly grantId?: string;
  readonly purpose?: GrantPurpose;
  readonly notBeforeMs?: number;
  readonly expiresAtMs?: number;
  readonly compartmentId?: string | null;
}

/** A paired phone whose disk, keys and clock outlive the app that runs on it. */
export class TestPhone {
  readonly clock = new FakeClock();
  readonly keys = new MemoryKeyStore();
  readonly marker = new MemoryTextFile();
  signingKeys: SigningKeys;
  readonly timer = new InstantTimer(new Set([DEFAULT_SETTINGS.sync.answerTimeoutMs]));
  transport: SyncTransport = new ScriptedTransport();
  settings: FieldSettings = DEFAULT_SETTINGS;
  private grantBatches = 0;

  constructor(
    readonly disk = new MemoryDisk(),
    readonly random = new CountingRandom(),
  ) {
    this.signingKeys = softwareSigningKeys(this.keys, random);
  }

  static async paired(): Promise<TestPhone> {
    const phone = new TestPhone();
    await beginPairing(phone.parts);
    await completePairing(phone.parts, REGISTRATION);
    return phone;
  }

  get store(): MemoryStore {
    return new MemoryStore(this.disk);
  }

  get parts(): PairingParts {
    const { keys, signingKeys, marker, store, clock } = this;
    return { keys, signingKeys, marker, store, clock };
  }

  start(store: DurableStore = this.store): Promise<FieldStart> {
    const { keys, signingKeys, marker, transport, clock, timer, random, settings } = this;
    const openStore = async () => ({ state: "OPEN", store }) as const;
    const parts = { keys, signingKeys, marker, transport, clock, timer, random, settings };
    return startField({ ...parts, openStore });
  }

  /** Start a paired app. Starting it twice gives two instances on one store. */
  async open(store?: DurableStore): Promise<FieldCore> {
    const start = await this.start(store);
    if (start.state !== "READY") throw new OfflineError("NOT_PAIRED", start.state);
    return start.core;
  }

  restart(): Promise<FieldCore> {
    this.disk.restart();
    return this.open();
  }

  /** The same keys on a copy of the disk as it is now, as a restored backup would be. */
  cloned(): TestPhone {
    const twin = new TestPhone(this.disk.copy(), new CountingRandom(2));
    for (const [name, value] of this.keys.values) twin.keys.values.set(name, value);
    twin.marker.text = this.marker.text;
    twin.clock.now = this.clock.now;
    twin.grantBatches = this.grantBatches;
    twin.settings = this.settings;
    return twin;
  }

  async grant(options: GrantOptions = {}): Promise<GrantRecord> {
    const terms = {
      grantId: options.grantId ?? GRANT_ID,
      notBeforeMs: options.notBeforeMs ?? this.clock.now - HOUR,
      expiresAtMs: options.expiresAtMs ?? this.clock.now + 72 * HOUR,
      attemptLimit: 5,
    };
    return {
      grant_id: terms.grantId,
      verifier: await makeVerifier(VERIFIER_KEY, terms, RIGHT_CODE, nobleHmacSha256),
      purpose: options.purpose ?? "HANDOVER",
      not_before_ms: terms.notBeforeMs,
      expires_at_ms: terms.expiresAtMs,
      attempt_limit: terms.attemptLimit,
      parcel_id: "parcel-1",
      leg_id: "leg-1",
      handover_id: "handover-9",
      from_holder: { kind: "LOCATION", id: "shop-1" },
      to_holder: { kind: "RECIPIENT", id: "recipient-1" },
      compartment_id: options.compartmentId ?? null,
    };
  }

  async grantBatch(
    arm: readonly GrantRecord[],
    revoke: readonly string[] = [],
  ): Promise<GrantBatch> {
    this.grantBatches += 1;
    const body = { device_id: DEVICE_ID, batch_sequence: this.grantBatches, arm, revoke };
    return signGrantBatch(body, platform);
  }

  /** Every event on the disk, after proving the whole chain with its signatures. */
  async provenEvents(): Promise<readonly DeviceEvent[]> {
    const core = await this.restart();
    if (core.log.health.state !== "SOUND") throw new Error("the log is damaged");
    const key = await this.signingKeys.find();
    if (key === null) throw new Error("the key is gone");
    const verifier = verifierOf(key);
    const stored = [...this.disk.records]
      .filter(([address]) => address.startsWith("events\u0000"))
      .sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([, value]) => (JSON.parse(value) as { event: DeviceEvent }).event);
    let previous: DeviceEvent | null = null;
    for (const event of stored) {
      const follows: boolean =
        previous === null
          ? event.sequence > 1 || event.prev_hash === GENESIS_HASH
          : event.sequence === previous.sequence + 1 && event.prev_hash === eventHash(previous);
      if (!follows || !isEventSignedBy(event, verifier)) throw new Error("the chain is broken");
      previous = event;
    }
    return stored;
  }
}
