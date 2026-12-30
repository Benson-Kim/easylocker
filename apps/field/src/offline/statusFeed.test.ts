import { expect, test, vi } from "vitest";

import { HOUR, TestPhone, transfer } from "./testing/phone";
import { FakeServer } from "./testing/server";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

test("a screen sees the queue grow, age and empty", async () => {
  const phone = await TestPhone.paired();
  phone.transport = new FakeServer();
  const core = await phone.open();
  const { status } = core;
  expect(status.getSnapshot()).toMatchObject({
    pendingCount: 0,
    oldestUnsyncedAgeMs: null,
    lastSync: null,
    deviceStatus: "ACTIVE",
    isCurrent: true,
  });
  await core.record(transfer("one"));
  phone.clock.now += HOUR;
  await status.refresh();
  expect(status.getSnapshot()).toMatchObject({ pendingCount: 1, oldestUnsyncedAgeMs: HOUR });
  phone.clock.now += 24 * HOUR;
  await status.refresh();
  expect(status.getSnapshot().queueAlert).toBe("TOO_OLD");
  await core.sync();
  await status.refresh();
  const lastSync = { outcome: "IN_SYNC", atMs: phone.clock.now };
  expect(status.getSnapshot()).toMatchObject({ pendingCount: 0, queueAlert: null, lastSync });
  expect((await phone.restart()).status.getSnapshot()).toMatchObject({ lastSync });
});

test("the age never goes below zero when the clock is set back", async () => {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  await core.record(transfer("one"));
  phone.clock.now += 2 * HOUR;
  await core.record(transfer("two"));
  phone.clock.now -= 1_000 * HOUR;
  await core.status.refresh();
  expect(core.status.getSnapshot().oldestUnsyncedAgeMs).toBe(2 * HOUR);
});

test("too many waiting events raise an alert without stopping the phone", async () => {
  const phone = await TestPhone.paired();
  phone.settings = { ...phone.settings, caps: { maxPending: 1, maxPendingAgeMs: HOUR } };
  const core = await phone.open();
  await core.record(transfer("one"));
  await core.record(transfer("two"));
  await core.status.refresh();
  expect(core.status.getSnapshot().queueAlert).toBe("TOO_MANY");
  expect((await core.record(transfer("three"))).sequence).toBe(3);
});

test("listeners hear changes only, and none after they leave", async () => {
  const phone = await TestPhone.paired();
  const { status } = await phone.open();
  let calls = 0;
  const leave = status.subscribe(() => {
    calls += 1;
  });
  const before = status.getSnapshot();
  await status.refresh();
  expect(status.getSnapshot()).toBe(before);
  expect(calls).toBe(0);
  status.syncStarted();
  expect([calls, status.getSnapshot().syncing]).toEqual([1, true]);
  leave();
  status.syncEnded(null);
  expect(calls).toBe(1);
});

test("a store that cannot be read marks the values as old", async () => {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  await phone.disk.idle();
  phone.disk.failAt(1, "ERROR");
  await core.status.refresh();
  expect(core.status.getSnapshot().isCurrent).toBe(false);
  await core.status.refresh();
  expect(core.status.getSnapshot().isCurrent).toBe(true);
});

test("an unpaired phone does not open", async () => {
  await expect(new TestPhone().open()).rejects.toMatchObject({ code: "NOT_PAIRED" });
});
