import { expect, test } from "vitest";

import { FakeClock, MemoryKeyStore } from "../offline/testing/fakes";
import { isTooEasy, Pins, TRIES } from "./pins";

const MARY = "mary-1";
const RIGHT = "7391";
const SECOND = 1_000;

async function phoneOf() {
  const keys = new MemoryKeyStore();
  const clock = new FakeClock();
  let made = 0;
  const random = { bytes: (length: number) => new Uint8Array(length).fill((made += 1)) };
  const pins = new Pins(keys, random, clock);
  await pins.set(MARY, RIGHT);
  return { keys, clock, pins, restarted: () => new Pins(keys, random, clock) };
}

test("the number opens, and is written nowhere", async () => {
  const { pins, keys } = await phoneOf();
  expect(await pins.check(MARY, RIGHT)).toEqual({ state: "RIGHT" });
  expect(await pins.has(MARY)).toBe(true);
  expect(await pins.has("rose-1")).toBe(false);
  const kept = [...keys.values].flat().join(" ");
  expect(kept).toContain("hash");
  expect(kept).not.toContain(RIGHT);
});

test("two people with one number do not look alike in the store", async () => {
  const { pins, keys } = await phoneOf();
  await pins.set("rose-1", RIGHT);
  const [one, other] = [...keys.values.values()].map(
    (text) => (JSON.parse(text) as { hash: string }).hash,
  );
  expect(one).not.toBe(other);
});

test("five wrong tries make everybody wait, longer each time, also after a restart", async () => {
  const { pins, clock, restarted } = await phoneOf();
  for (let left = TRIES - 1; left > 0; left -= 1) {
    expect(await pins.check(MARY, "0000")).toEqual({ state: "WRONG", triesLeft: left });
  }
  expect(await pins.check(MARY, "0000")).toEqual({ state: "WAIT", forMs: 30 * SECOND });
  expect(await restarted().check(MARY, RIGHT)).toEqual({ state: "WAIT", forMs: 30 * SECOND });
  clock.now += 29 * SECOND;
  expect(await pins.waitMs(MARY)).toBe(SECOND);
  clock.now += SECOND;
  expect(await pins.check(MARY, "0000")).toEqual({ state: "WAIT", forMs: 120 * SECOND });
  clock.now += 120 * SECOND;
  expect(await pins.check(MARY, "0000")).toEqual({ state: "WAIT", forMs: 600 * SECOND });
  clock.now += 600 * SECOND;
  expect(await pins.check(MARY, RIGHT)).toEqual({ state: "RIGHT" });
  expect(await pins.check(MARY, "0000")).toEqual({ state: "WRONG", triesLeft: TRIES - 1 });
});

test("one person who waits does not keep another one from working", async () => {
  const { pins } = await phoneOf();
  await pins.set("rose-1", "8052");
  for (let tried = 0; tried < TRIES; tried += 1) await pins.check(MARY, "0000");
  expect(await pins.check("rose-1", "8052")).toEqual({ state: "RIGHT" });
});

test("a clock that is put back does not shorten the wait, and does not make it endless", async () => {
  const { pins, clock } = await phoneOf();
  for (let tried = 0; tried < TRIES; tried += 1) await pins.check(MARY, "0000");
  clock.now -= 3_600 * SECOND;
  expect(await pins.waitMs(MARY)).toBe(30 * SECOND);
  clock.now += 30 * SECOND;
  expect(await pins.check(MARY, RIGHT)).toEqual({ state: "RIGHT" });
});

test("closing the app in the middle of a try wins no further one", async () => {
  const { pins, keys } = await phoneOf();
  void pins.check(MARY, "0000");
  await expect
    .poll(() => (JSON.parse(keys.values.get(`pin.${MARY}`) ?? "{}") as { wrong: number }).wrong)
    .toBe(1);
});

test.each(["0000", "7777", "1234", "4321", "9012", "2109"])("%s is too easy", async (pin) => {
  const { pins } = await phoneOf();
  expect(isTooEasy(pin)).toBe(true);
  await expect(pins.set(MARY, pin)).rejects.toThrow();
});

test.each(["7391", "1357", "2020", "1122"])("%s may be used", (pin) => {
  expect(isTooEasy(pin)).toBe(false);
});

test.each(["739", "73911", "73a1", ""])("%j is no number of four digits", async (pin) => {
  await expect((await phoneOf()).pins.set(MARY, pin)).rejects.toThrow();
});

test("whoever forgot it starts again with none", async () => {
  const { pins } = await phoneOf();
  await pins.forget(MARY);
  expect(await pins.has(MARY)).toBe(false);
  expect(await pins.waitMs(MARY)).toBe(0);
});
