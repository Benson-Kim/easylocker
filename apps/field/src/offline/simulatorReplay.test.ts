import type { CodeEntry } from "@easylocker/rules";
import { expect, test } from "vitest";

import { CodeDesk } from "./codeDesk";
import { ed25519Signer, fromHex } from "./crypto";
import { createLog, EventLog } from "./eventLog";
import { GrantVault } from "./grantVault";
import { FakeClock } from "./testing/fakes";
import { MemoryDisk, MemoryStore } from "./testing/memoryStore";
import { readScenario, SCENARIOS, seeds, seedsOf } from "./testing/simulator";
import type { DeviceEvent } from "./wire/deviceEvent";
import type { GrantBatch } from "./wire/grantBatch";

function entryOf(grantId: unknown): CodeEntry {
  const found = seeds.entries.find(({ grant_id }) => grant_id === grantId);
  if (found === undefined) throw new Error("no such grant in the fixtures");
  const [code, phoneSuffix] = found.entry;
  return { code, phoneSuffix };
}

async function simulatedPhone(deviceId: string) {
  const { signing_seed, mac_seed, platform_seed } = seedsOf(deviceId);
  const signer = ed25519Signer(fromHex(signing_seed));
  const store = new MemoryStore(new MemoryDisk());
  const clock = new FakeClock();
  await store.transaction((tx) => createLog(tx, { deviceId, publicKey: signer.publicKey }));
  const log = await EventLog.open({ deviceId, signer, store, clock });
  const platformPublicKey = ed25519Signer(fromHex(platform_seed)).publicKey;
  const vault = new GrantVault({ deviceId, platformPublicKey, store });
  const desk = new CodeDesk({ verifierKey: fromHex(mac_seed), store, clock, log });
  return { log, vault, desk, clock };
}

interface Recorded {
  readonly events: Map<number, DeviceEvent>;
  readonly grants: GrantBatch[];
}

function byDevice(name: (typeof SCENARIOS)[number]) {
  const phones = new Map<string, Recorded>();
  const of = (deviceId: string) => {
    const phone: Recorded = phones.get(deviceId) ?? { events: new Map(), grants: [] };
    phones.set(deviceId, phone);
    return phone;
  };
  for (const line of readScenario(name)) {
    if (line.type === "grant_batch") of(line.batch.device_id).grants.push(line.batch);
    if (line.type !== "batch") continue;
    for (const event of line.batch.events) of(event.device_id).events.set(event.sequence, event);
  }
  return phones;
}

const HONEST = SCENARIOS.filter((name) => name !== "log-tampered" && name !== "sequence-gap");

test.each(HONEST)("the log rebuilds %s byte for byte", async (name) => {
  for (const [deviceId, { events, grants }] of byDevice(name)) {
    const { log, vault, desk, clock } = await simulatedPhone(deviceId);
    const arming = grants.filter(({ revoke }) => revoke.length === 0);
    for (const batch of arming) await vault.accept(batch);
    for (const event of events.values()) {
      clock.now = event.occurred_at_ms;
      const { grant_id: grantId } = event.payload;
      const idempotencyKey = event.idempotency_key;
      const written =
        typeof grantId === "string" && event.kind === "HANDOVER"
          ? (await desk.check({ grantId, entry: entryOf(grantId), idempotencyKey })).event
          : await log.append({ kind: event.kind, payload: event.payload, idempotencyKey });
      expect(written).toEqual(event);
    }
    expect(await log.unacknowledged(1_000)).toEqual([...events.values()]);
  }
});
