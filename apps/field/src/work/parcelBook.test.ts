import { expect, test, vi } from "vitest";

import { TransportError } from "../offline/errors";
import type { FieldRecord } from "../offline/recorder";
import {
  GRANT_ID,
  movement,
  REGISTRATION,
  RIGHT_CODE,
  TestPhone,
  WRONG_CODE,
} from "../offline/testing/phone";
import { beginPairing, completePairing } from "../offline/pairing";
import { FakeServer } from "../offline/testing/server";
import { AppRecords } from "./appRecords";
import { keepingOutcomes, keepOutcome, type Outcome } from "./outcomes";
import { ParcelBook, recordLines } from "./parcelBook";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));

const ME = { kind: "RIDER", id: "rider-1" } as const;
const OTHER_RIDER = { kind: "RIDER", id: "rider-2" } as const;
const SHOP = { kind: "LOCATION", id: "shop-1" } as const;

const NEW_DEVICE = { ...REGISTRATION, deviceId: "22222222-2222-4222-8222-222222222222" };

type Transfer = FieldRecord<"TRANSFER">;
const take = (parcelId: string): Transfer => ({
  kind: "TRANSFER",
  payload: { ...movement, parcel_id: parcelId, from_holder: SHOP, to_holder: ME },
  idempotencyKey: `take ${parcelId}`,
});
const give = (parcelId: string, to: typeof SHOP | typeof OTHER_RIDER = SHOP): Transfer => ({
  kind: "TRANSFER",
  payload: { ...movement, parcel_id: parcelId, from_holder: ME, to_holder: to },
  idempotencyKey: `give ${parcelId}`,
});

/** Says about each event what the test decides, as the real server does in `results`. */
class JudgingServer extends FakeServer {
  readonly says = new Map<number, readonly [Outcome["outcome"], Outcome["reason"]]>();

  override async exchange(...args: Parameters<FakeServer["exchange"]>) {
    const answer = await super.exchange(...args);
    const results = args[0].events.map(({ sequence }) => {
      const [outcome, reason] = this.says.get(sequence) ?? ["APPLIED", null];
      return { sequence, outcome, reason };
    });
    return { ...answer, body: { ...(answer.body as object), results } };
  }
}

async function riderPhone() {
  const phone = await TestPhone.paired();
  const server = new JudgingServer();
  const records = new AppRecords(phone.store);
  phone.transport = keepingOutcomes(server, () => records);
  const core = await phone.open();
  return { phone, server, core, records, book: new ParcelBook(records, core.log, ME) };
}

const ids = (items: readonly { readonly parcelId: string }[]) => items.map((i) => i.parcelId);

test("a parcel is with the rider from the record that took it to the one that gave it", async () => {
  const { core, book } = await riderPhone();
  await core.record(take("a"));
  await core.record(take("b"));
  expect(ids((await book.read()).held)).toEqual(["a", "b"]);
  await core.record(give("a"));
  const after = await book.read();
  expect(ids(after.held)).toEqual(["b"]);
  expect(after.unconfirmed[0]?.release).toMatchObject({ recordState: "WAITING", isProven: false });
});

test("a hand-in stays the rider's until the other side has recorded it", async () => {
  const { core, book, server, records } = await riderPhone();
  await core.record(take("a"));
  await core.record(give("a"));
  await core.sync();
  expect((await book.read()).unconfirmed[0]?.release?.recordState).toBe("UNCONFIRMED");
  server.says.set(4, ["DUPLICATE", null]);
  await core.record(take("b"));
  await core.record(give("b"));
  await core.sync();
  expect(ids((await book.read()).unconfirmed)).toEqual(["a", "b"]);
  await hears(records, 4, { outcome: "DUPLICATE", withYou: false });
  expect(ids((await book.read()).unconfirmed)).toEqual(["a"]);
});

/** What the server answers when the phone asks what became of a record. */
const hears = (
  records: AppRecords,
  sequence: number,
  {
    outcome = "APPLIED",
    reason = null,
    ...later
  }: Partial<Outcome & NonNullable<Outcome["later"]>>,
) =>
  records.within((tx) =>
    keepOutcome(tx, {
      sequence,
      outcome,
      reason,
      later: { awaitsOtherSide: false, correctedAtMs: null, withYou: null, ...later },
    }),
  );

test("that the server had a record already settles nothing, because it may have refused it", async () => {
  const { core, book, server, records } = await riderPhone();
  await core.record(take("a"));
  await core.record(give("a"));
  server.says.set(2, ["DUPLICATE", null]);
  await core.sync();
  const before = await book.read();
  expect(before.answers.get("a")).toBe("SENT");
  expect(before.asking.inDoubt).not.toBeNull();
  await hears(records, 2, { outcome: "CONFLICT", reason: "NOT_HOLDER", withYou: true });
  const after = await book.read();
  expect([ids(after.refused), ids(after.changes)]).toEqual([["a"], []]);
  expect(after.asking.inDoubt).toBeNull();
});

test("a word of a later server is not settled, and never done", async () => {
  const { core, book, server, records } = await riderPhone();
  server.says.set(1, ["HALF_APPLIED" as Outcome["outcome"], null]);
  await core.record(take("a"));
  await core.sync();
  expect((await book.read()).answers.get("a")).toBe("SENT");
  await hears(records, 1, { outcome: "applied" as Outcome["outcome"], withYou: false });
  const { answers, held, changes } = await book.read();
  expect([answers.get("a"), ids(held), changes]).toEqual(["SENT", ["a"], []]);
});

test("a confirmed parcel that staff put with somebody else leaves the list, and the rider reads it once", async () => {
  const { core, book, records } = await riderPhone();
  await core.record(take("a"));
  await core.sync();
  await hears(records, 1, { withYou: true });
  expect(ids((await book.read()).held)).toEqual(["a"]);

  await hears(records, 1, { withYou: false, correctedAtMs: 5 });
  const after = await book.read();
  expect(ids(after.held)).toEqual([]);
  expect(after.changes).toMatchObject([
    { parcelId: "a", isWithMe: false, correctedAtMs: 5, isByPerson: true },
  ]);

  await book.readChange("a");
  expect((await book.read()).changes).toEqual([]);
  await hears(records, 1, { withYou: false, correctedAtMs: 5 });
  expect((await book.read()).changes).toEqual([]);
  await hears(records, 1, { withYou: true, correctedAtMs: 9 });
  expect(ids((await book.read()).held)).toEqual(["a"]);
});

test("a hand-in that staff undo is with the rider again", async () => {
  const { core, book, records } = await riderPhone();
  await core.record(take("a"));
  await core.record(give("a"));
  await core.sync();
  await hears(records, 2, { outcome: "RESOLVED", reason: "NOT_HOLDER", withYou: true });
  const { held, changes, unconfirmed } = await book.read();
  expect([ids(held), ids(unconfirmed)]).toEqual([["a"], []]);
  expect(held[0]?.release).toBeNull();
  expect(changes).toMatchObject([{ isWithMe: true, isByPerson: true }]);
});

test("a refused hand-in that staff accept is over, without a word of alarm", async () => {
  const { core, book, records } = await riderPhone();
  await core.record(take("a"));
  await core.record(give("a"));
  await core.sync();
  await hears(records, 2, { outcome: "RESOLVED", reason: "NOT_HOLDER", withYou: false });
  const { held, unconfirmed, refused, changes, answers } = await book.read();
  expect([held, unconfirmed, refused, changes]).toEqual([[], [], [], []]);
  expect(answers.get("a")).toBe("DECIDED");
});

test("a parcel the shop took and the rider forgot to give is said to have left", async () => {
  const { core, book, records } = await riderPhone();
  await core.record(take("a"));
  await core.sync();
  await hears(records, 1, { withYou: false });
  const { held, changes } = await book.read();
  expect([ids(held), changes[0]?.isByPerson]).toEqual([[], false]);
});

test("what is newer on this phone is not undone by an older answer", async () => {
  const { core, book, records } = await riderPhone();
  await core.record(take("a"));
  await core.record(give("a"));
  await core.sync();
  await hears(records, 1, { withYou: false });
  await hears(records, 2, { withYou: false });
  await core.record({ ...take("a"), idempotencyKey: "took it back" });
  const { held, changes } = await book.read();
  expect([ids(held), changes]).toEqual([["a"], []]);
});

test("a hand-in that was not accepted comes back to the rider's list, with the reason", async () => {
  const { core, book, server, records } = await riderPhone();
  server.says.set(2, ["CONFLICT", "NOT_HOLDER"]);
  await core.record(take("a"));
  await core.record(give("a"));
  await core.sync();
  const { held, refused, unconfirmed } = await book.read();
  expect([ids(held), ids(refused), ids(unconfirmed)]).toEqual([["a"], ["a"], []]);
  const { lines } = await recordLines(core.log, records, 1);
  expect(lines).toMatchObject([{ state: "REFUSED", reason: "NOT_HOLDER" }]);
});

test("another rider on the other side is not this rider", async () => {
  const { core, book } = await riderPhone();
  await core.record(take("a"));
  await core.record(give("a", OTHER_RIDER));
  expect(ids((await book.read()).held)).toEqual([]);
});

async function withCode() {
  const all = await riderPhone();
  const grant = await all.phone.grant({ grantId: GRANT_ID });
  await all.core.grants.accept(await all.phone.grantBatch([{ ...grant, from_holder: ME }]));
  await all.core.record(take(grant.parcel_id));
  const check = (entry: typeof RIGHT_CODE, key: string) =>
    all.core.checkCode({ grantId: GRANT_ID, entry, idempotencyKey: key });
  return { ...all, check, parcelId: grant.parcel_id };
}

test("a right code leaves one thing to do, giving the parcel, and that survives a restart", async () => {
  const { check, book, phone, parcelId, records } = await withCode();
  await check(RIGHT_CODE, "code");
  expect(ids((await book.read()).toGive)).toEqual([parcelId]);
  const again = new ParcelBook(records, (await phone.restart()).log, ME);
  expect(ids((await again.read()).toGive)).toEqual([parcelId]);
  await again.gave(parcelId, 5);
  await again.gave(parcelId, 9);
  const after = await again.read();
  expect([ids(after.toGive), ids(after.held)]).toEqual([[], []]);
});

test("a used code and a parcel still in the hand is a state of its own, until it is given", async () => {
  const { check, book, parcelId } = await withCode();
  await check(RIGHT_CODE, "code");
  await book.stillHave(parcelId, 7);
  const kept = await book.read();
  expect([ids(kept.toGive), ids(kept.stillHere), ids(kept.held)]).toEqual([
    [],
    [parcelId],
    [parcelId],
  ]);
  await book.gave(parcelId, 9);
  const after = await book.read();
  expect([ids(after.stillHere), ids(after.held)]).toEqual([[], []]);
});

test("wrong codes count down and move nothing", async () => {
  const { check, book, core, parcelId } = await withCode();
  expect(await core.grants.triesLeft(GRANT_ID)).toBe(5);
  await check(WRONG_CODE, "try 1");
  await check(WRONG_CODE, "try 1");
  expect(await core.grants.triesLeft(GRANT_ID)).toBe(4);
  expect(ids((await book.read()).held)).toEqual([parcelId]);
  expect(await core.grants.triesLeft("00000000-0000-4000-8000-000000000000")).toBeNull();
});

test("a sync that fails keeps every record as waiting", async () => {
  const { core, phone, records, book } = await riderPhone();
  phone.transport = { exchange: () => Promise.reject(new TransportError("NO_ANSWER")) };
  const offline = await phone.open();
  await offline.record(take("a"));
  await offline.sync();
  expect((await book.read()).held[0]?.takeState).toBe("WAITING");
  expect((await recordLines(core.log, records, 9)).lines).toMatchObject([{ state: "WAITING" }]);
});

test("a phone that is paired again still knows what its rider holds, and what became of each record", async () => {
  const { phone, core, server, records, book: before } = await riderPhone();
  server.says.set(2, ["CONFLICT", "NOT_HOLDER"]);
  await core.record(take("a"));
  await core.record(give("a"));
  await core.sync();
  await before.read();
  phone.clock.now += 1;
  await core.record(take("b"));
  await phone.disk.idle();
  phone.keys.values.clear();
  await beginPairing(phone.parts);
  await completePairing(phone.parts, NEW_DEVICE);
  const again = await phone.open();
  const book = new ParcelBook(records, again.log, ME);
  const after = await book.read();
  expect([ids(after.held), ids(after.refused)]).toEqual([["a", "b"], ["a"]]);
  expect(after.held[1]?.takeState).toBe("WAITING");
  const part = await again.left.next(9);
  if (part) await again.left.accepted(part, 3);
  expect((await book.read()).held[1]?.takeState).toBe("SENT");
  await again.record(give("b"));
  expect(ids((await book.read()).held)).toEqual(["a"]);
});

test("someone else who pairs the phone sees nothing of what the person before them held", async () => {
  const { core, phone, records, book } = await riderPhone();
  await core.record(take("a"));
  await book.read();
  await phone.disk.idle();
  phone.keys.values.clear();
  await beginPairing(phone.parts);
  await completePairing(phone.parts, NEW_DEVICE);
  const again = await phone.open();
  expect(ids((await new ParcelBook(records, again.log, OTHER_RIDER).read()).held)).toEqual([]);
  expect((await again.left.next(9))?.events).toHaveLength(1);
});

test("the server's words are kept only when they are about a numbered record", async () => {
  const { records } = await riderPhone();
  const kept = { sequence: 3, outcome: "APPLIED", reason: null };
  const results = [null, { sequence: "1", outcome: "APPLIED" }, { sequence: 2 }, kept];
  const inner = { exchange: async () => ({ body: { results }, serverTimeMs: null }) };
  const batch = { batch_id: "b", device_id: "d", sent_at_ms: 1, events: [] };
  await keepingOutcomes(inner, () => records).exchange(batch, new AbortController().signal);
  expect(await records.all("app_outcomes")).toEqual([kept]);
});
