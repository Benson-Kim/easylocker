import type { LaterEventResult, Questions } from "@easylocker/contracts";
import { expect, test, vi } from "vitest";

import { signerFrom } from "../offline/crypto";
import { FakeClock, InstantTimer } from "../offline/testing/fakes";
import { DEVICE_ID, TestPhone } from "../offline/testing/phone";
import { knowsNoSuchAddress, says } from "../offline/testing/says";
import { isRequestSignedBy } from "../offline/wire/deviceRequest";
import { AppRecords } from "../work/appRecords";
import type { Outcome } from "../work/outcomes";
import type { Asking } from "../work/parcelBook";
import { ApiClient } from "./apiClient";
import { askAgain, AT_REST_MS, SOON_MS } from "./askAgain";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));

type Question = Questions["POST /device-outcomes"];
const MINUTE = 60_000;
const AT_REST: Asking = { openSinceMs: null, inDoubt: null, logs: [] };

const became = (sequence: number, change: Partial<LaterEventResult> = {}): LaterEventResult => ({
  sequence,
  outcome: "APPLIED",
  reason: null,
  awaits_other_side: false,
  corrected_at_ms: null,
  with_you: true,
  left_while_stopped: false,
  ...change,
});

const heard = (asked: Question, atMs: number, results: LaterEventResult[], next?: number) =>
  says("POST /device-outcomes", {
    log_of: asked.log_of,
    through_ms: atMs,
    next_after: next ?? null,
    results,
  });

async function phoneThat(answer: (asked: Question) => Response | Promise<Response>) {
  const phone = await TestPhone.paired();
  await phone.open();
  const key = await phone.signingKeys.find();
  if (key === null) throw new Error("no key");
  const signer = signerFrom(key);
  const clock = new FakeClock();
  const records = new AppRecords(phone.store);
  const asked: Question[] = [];
  const requests: RequestInit[] = [];
  const api = new ApiClient({
    address: "https://server.invalid",
    timer: new InstantTimer(new Set([20_000])),
    token: async () => "session",
    fetch: async (_, init = {}) => {
      requests.push(init);
      const text = new TextDecoder().decode(init.body as Uint8Array<ArrayBuffer>);
      const question = JSON.parse(text) as Question;
      asked.push(question);
      return answer(question);
    },
  });
  const ask = (asking: Partial<Asking> = {}, isWanted = false) =>
    askAgain({
      api,
      deviceId: DEVICE_ID,
      signer,
      records,
      clock,
      asking: { ...AT_REST, ...asking },
      isWanted,
    });
  const kept = () => records.all<Outcome>("app_outcomes");
  return { phone, clock, records, asked, requests, signer, ask, kept };
}

test("the question is small, signed for this purpose, and carries no session", async () => {
  const { ask, asked, requests, signer } = await phoneThat((one) => heard(one, 5, []));
  expect(await ask()).toBe("HEARD");
  expect(asked).toEqual([
    { device_id: DEVICE_ID, log_of: DEVICE_ID, changed_since_ms: null, after: 0 },
  ]);
  const { body, headers } = requests[0] ?? {};
  const bytes = body as Uint8Array;
  const signature = new Headers(headers).get("Device-Signature") ?? "";
  expect(isRequestSignedBy("outcomes", bytes, signature, signer)).toBe(true);
  expect(isRequestSignedBy("sync", bytes, signature, signer)).toBe(false);
  expect(new Headers(headers).get("Authorization")).toBeNull();
  expect(bytes.length).toBeLessThan(200);
});

test("a phone that was off for days asks only for what changed since it last heard", async () => {
  const { ask, asked, clock, kept } = await phoneThat((one) =>
    one.changed_since_ms === null
      ? heard(one, 1_000, [became(1), became(2, { awaits_other_side: true })])
      : heard(one, 2_000, [became(2, { with_you: false, corrected_at_ms: 1_500 })]),
  );
  await ask();
  clock.now += 6 * 24 * 60 * MINUTE;
  await ask();
  expect(asked[1]?.changed_since_ms).toBe(1_000);
  expect((await kept())[1]?.later).toEqual({
    awaitsOtherSide: false,
    correctedAtMs: 1_500,
    withYou: false,
  });
});

test("a list that breaks off goes on where it stopped, and misses nothing", async () => {
  let isDown = false;
  const { ask, asked, kept } = await phoneThat((one) => {
    if (isDown) throw new TypeError("network");
    isDown = one.after === 0;
    return one.after === 0 ? heard(one, 1_000, [became(1)], 1) : heard(one, 9_000, [became(2)]);
  });
  expect(await ask()).toBe("NO_NETWORK");
  isDown = false;
  expect(await ask()).toBe("HEARD");
  expect(asked.map(({ after }) => after)).toEqual([0, 1, 1]);
  expect(await kept()).toHaveLength(2);
  await ask({}, true);
  expect(asked[3]).toMatchObject({ changed_since_ms: 1_000, after: 0 });
});

test("nothing open is asked about every half hour, something new sooner, and something old seldom", async () => {
  const { ask, asked, clock } = await phoneThat((one) => heard(one, 1, []));
  await ask();
  clock.now += AT_REST_MS - 1;
  expect(await ask()).toBe("NOT_YET");
  const isNew = { openSinceMs: clock.now };
  expect(await ask(isNew)).toBe("HEARD");
  clock.now += SOON_MS - 1;
  expect(await ask(isNew)).toBe("NOT_YET");
  clock.now += 1;
  expect(await ask(isNew)).toBe("HEARD");
  const isOld = { openSinceMs: clock.now - 90 * MINUTE };
  clock.now += 15 * MINUTE;
  expect(await ask(isOld)).toBe("NOT_YET");
  clock.now += 10 * MINUTE;
  expect(await ask(isOld)).toBe("HEARD");
  expect(asked).toHaveLength(4);
});

test("somebody who presses is not put off, and a record in doubt is asked about at once", async () => {
  const { ask, clock } = await phoneThat((one) => heard(one, 1, []));
  await ask();
  clock.now += 1;
  expect(await ask({ inDoubt: "7" })).toBe("HEARD");
  expect(await ask({ inDoubt: "7" })).toBe("NOT_YET");
  expect(await ask({ inDoubt: "8" })).toBe("HEARD");
  expect(await ask({}, true)).toBe("HEARD");
});

test("a clock that was put back does not keep the phone from asking", async () => {
  const { ask, clock } = await phoneThat((one) => heard(one, 1, []));
  await ask();
  clock.now -= 48 * 60 * MINUTE;
  expect(await ask()).toBe("HEARD");
});

test("a server that says to wait is left alone for as long as it says, also when pressed", async () => {
  const error = { error: { code: "too_many_requests", message: "m", reference: "A" } };
  const headers = { "retry-after": "600" };
  const { ask, asked, clock } = await phoneThat(() =>
    Response.json(error, { status: 429, headers }),
  );
  expect(await ask()).toBe("REFUSED");
  clock.now += 9 * MINUTE;
  expect(await ask({ inDoubt: "7" }, true)).toBe("NOT_YET");
  clock.now += MINUTE;
  await ask({ inDoubt: "7" });
  expect(asked).toHaveLength(2);
});

test("an older server without this question is asked again only hours later", async () => {
  const { ask, asked, clock } = await phoneThat(knowsNoSuchAddress);
  expect(await ask({ inDoubt: "7" })).toBe("NOT_AVAILABLE");
  clock.now += 60 * MINUTE;
  expect(await ask({ inDoubt: "7" })).toBe("NOT_YET");
  expect(asked).toHaveLength(1);
});

test("the records of a lost key are asked about too, and one refusal stops only that log", async () => {
  const refused = { error: { code: "not_your_log", message: "m", reference: "A" } };
  const { ask, asked, kept } = await phoneThat((one) =>
    one.log_of === "log-1"
      ? Response.json(refused, { status: 404 })
      : heard(one, 1, [became(7, { with_you: false })]),
  );
  expect(await ask({ logs: ["log-1", "log-2"] })).toBe("HEARD");
  expect(asked.map(({ log_of }) => log_of)).toEqual([DEVICE_ID, "log-1", "log-2"]);
  expect((await kept()).map(({ log, sequence }) => [log, sequence])).toEqual([
    [undefined, 7],
    ["log-2", 7],
  ]);
});
