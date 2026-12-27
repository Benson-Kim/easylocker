import { beforeEach, describe, expect, test, vi } from "vitest";

import { createServerClock } from "./serverClock";

const NOW = Date.parse("2026-12-24T11:12:00Z");
const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

let shown: number;
let steady: number;
const pass = (time: number) => {
  shown += time;
  steady += time;
};
const open = () => createServerClock({ shown: () => shown, steady: () => steady });
const saying = (at: number) => new Headers({ Date: new Date(at).toUTCString() });
/** One question and its answer, which the server gives half way. */
const ask = (clock: ReturnType<typeof open>, at: number, took = 0) => {
  const answered = clock.asking();
  pass(took);
  answered(saying(at + took / 2));
};
const wrongBy = (clock: ReturnType<typeof open>, at: number) => clock() - at;

beforeEach(() => {
  shown = NOW;
  steady = 5_000;
});

describe("the server's time", () => {
  test.each([
    ["a day ahead", DAY],
    ["a day behind", -DAY],
    ["years behind, as after a flat battery", -20 * 365 * DAY],
  ])("is told by a phone that is %s", (_, wrong) => {
    shown += wrong;
    const clock = open();
    expect(wrongBy(clock, NOW)).toBe(wrong);
    ask(clock, NOW);
    expect(wrongBy(clock, NOW)).toBeLessThanOrEqual(1_000);
    pass(20 * MINUTE);
    expect(wrongBy(clock, NOW + 20 * MINUTE)).toBeGreaterThanOrEqual(0);
    expect(wrongBy(clock, NOW + 20 * MINUTE)).toBeLessThanOrEqual(1_000);
  });

  test("is known from the page itself, before anything else is asked", () => {
    shown += DAY;
    const clock = open();
    const askedAt = steady;
    pass(4_000);
    clock.startFrom(NOW + 2_000, askedAt);
    expect(wrongBy(clock, NOW + 4_000)).toBeGreaterThanOrEqual(0);
    expect(wrongBy(clock, NOW + 4_000)).toBeLessThanOrEqual(3_000);
  });

  test("is never behind what an answer said, however long the answer took", () => {
    const clock = open();
    ask(clock, NOW, 20_000);
    expect(clock()).toBeGreaterThanOrEqual(NOW + 10_000);
    expect(clock()).toBeLessThanOrEqual(NOW + 31_000);
  });

  test("goes on while a phone sleeps and stops its steady count", () => {
    const clock = open();
    ask(clock, NOW);
    shown += 40 * MINUTE;
    expect(clock()).toBeGreaterThanOrEqual(NOW + 40 * MINUTE);
  });

  test("goes on when somebody sets the phone back", () => {
    const clock = open();
    ask(clock, NOW);
    steady += 10 * MINUTE;
    shown = NOW - DAY;
    expect(wrongBy(clock, NOW + 10 * MINUTE)).toBeLessThanOrEqual(1_000);
    expect(wrongBy(clock, NOW + 10 * MINUTE)).toBeGreaterThanOrEqual(0);
  });

  test("is put right by the next answer when somebody sets the phone ahead, and says so", () => {
    const clock = open();
    ask(clock, NOW);
    const onSet = vi.fn();
    const stop = clock.subscribe(onSet);
    shown += DAY;
    ask(clock, NOW);
    expect(wrongBy(clock, NOW)).toBeLessThanOrEqual(1_000);
    expect(onSet).toHaveBeenCalledOnce();
    stop();
    shown += DAY;
    ask(clock, NOW);
    expect(onSet).toHaveBeenCalledOnce();
  });

  test("does not jump about when answers only differ in how long they took", () => {
    const clock = open();
    ask(clock, NOW);
    const onSet = vi.fn();
    clock.subscribe(onSet);
    for (const took of [3_000, 50, 12_000]) ask(clock, NOW + (steady - 5_000), took);
    expect(onSet).not.toHaveBeenCalled();
  });

  test.each([new Headers(), new Headers({ Date: "yesterday" })])(
    "is not touched by an answer that does not say it",
    (headers) => {
      const clock = open();
      clock.asking()(headers);
      expect(clock()).toBe(NOW);
    },
  );
});
