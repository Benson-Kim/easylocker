import { expect, test } from "vitest";

import { runningNotice, startNotice } from "./startNotice";
import { TestPhone } from "./offline/testing/phone";

test("each state that cannot record has its own page", async () => {
  const fresh = await new TestPhone().start();
  if (fresh.state === "READY") throw new Error("a new phone is not paired");
  expect(startNotice(fresh)).toEqual({ page: "PAIR" });

  const phone = await TestPhone.paired();
  await phone.signingKeys.remove();
  const lost = await phone.start();
  if (lost.state === "READY") throw new Error("the key is gone");
  expect(startNotice(lost)).toEqual({ page: "KEY_LOST", unsent: 0 });

  const locked = { state: "STORE_LOCKED", reason: "KEY_MISSING", previous: null } as const;
  expect(startNotice(locked)).toEqual({ page: "STORE_LOCKED", deviceId: null });
});

const well = {
  stopped: null,
  log: { state: "SOUND", repaired: false },
  deviceStatus: "ACTIVE",
  isCurrent: true,
} as const;

test("a paired phone works unless it was stopped, damaged or waits for approval", () => {
  expect(runningNotice(well)).toBeNull();
  expect(runningNotice({ ...well, deviceStatus: "SUSPENDED" })).toBeNull();
  expect(runningNotice({ ...well, deviceStatus: "REGISTERED" })).toEqual({
    page: "WAITS_FOR_APPROVAL",
  });
  expect(runningNotice({ ...well, stopped: "REVOKED", deviceStatus: "REVOKED" })).toEqual({
    page: "STOPPED",
    why: "REVOKED",
  });
  expect(runningNotice({ ...well, stopped: "SERVER_KNOWS_MORE" })).toMatchObject({ why: "COPY" });
  const damaged = { state: "DAMAGED", damage: "EVENT_ALTERED", sequence: 1 } as const;
  expect(runningNotice({ ...well, log: damaged })).toMatchObject({ why: "DAMAGED" });
});
