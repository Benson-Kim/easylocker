import { unheardOf } from "../../lib/testing/page";
import { describe, expect, test } from "vitest";

import {
  bookingRequest,
  emptyForm,
  isStarted,
  payOnDeliveryOf,
  asPicked,
  placeProblems,
  sidesOf,
  problemsIn,
  quoteRequestOf,
  recipientClashes,
  SECTIONS,
  settleRecipient,
  sizeOf,
  withRecipient,
} from "./model";
import { HEAVIEST_PARCEL_KG, SIZE_PRESETS, WEIGHT_BANDS_KG } from "../../lib/parcelSizes";
import { fieldProblemsFrom, refusalFor, sectionOf } from "./refusals";
import { doorForm, place, quoteOf, saved } from "./testing";

const [option] = quoteOf().options;
if (!option) throw new Error("the sample quote has no option");

describe("the form", () => {
  test("a complete one has no problems, an empty one names every required field", () => {
    expect(problemsIn(doorForm, SECTIONS)).toEqual({});
    expect(Object.keys(problemsIn(emptyForm, SECTIONS)).sort()).toEqual([
      "acceptsRule",
      "address",
      "contents",
      "declaredValue",
      "fromArea",
      "lengthCm",
      "name",
      "phone",
      "refusedGoods",
      "service",
      "toArea",
      "weightKg",
    ]);
  });

  test("the second phone number has to be the same number, however it is written", () => {
    const again = (phoneAgain: string) => problemsIn({ ...doorForm, phoneAgain }, ["recipient"]);
    expect(again("+254712000111")).toEqual({});
    expect(again("0712 000 112")).toEqual({ phoneAgain: "book.problem.phoneAgain" });
  });

  test.each(SIZE_PRESETS)("$id says how big it is, and nothing about its weight", ({ id }) => {
    const form = { ...emptyForm, sizePreset: id };
    expect(sizeOf(form)).toBeNull();
    expect(problemsIn(form, ["parcel"])).toHaveProperty("weightKg");
    expect(problemsIn(form, ["parcel"])).not.toHaveProperty("lengthCm");
    expect(sizeOf({ ...form, weightBand: 5 })).toMatchObject({ lengthMm: 550, weightG: 5_000 });
  });

  test("what was typed wins over what was picked, each for itself", () => {
    const picked = { ...emptyForm, sizePreset: "medium" as const, weightBand: 5 };
    const sides = { lengthCm: "40", widthCm: "30", heightCm: "20" };
    expect(sizeOf({ ...picked, ...sides })).toEqual({
      lengthMm: 400,
      widthMm: 300,
      heightMm: 200,
      weightG: 5_000,
    });
    expect(sizeOf({ ...picked, weightKg: "2.5" })).toMatchObject({ heightMm: 160, weightG: 2_500 });
    const half = problemsIn({ ...picked, lengthCm: "40" }, ["parcel"]);
    expect(Object.keys(half)).toEqual(expect.arrayContaining(["widthCm", "heightCm"]));
  });

  test("each preset needs a bigger locker door than the one before it, and no more than one", () => {
    const doors = [65, 170, 360].map((heightMm) => ({
      lengthMm: 580,
      widthMm: 360,
      heightMm,
      weightG: 15_000,
    }));
    const smallest = SIZE_PRESETS.map(({ id }) => {
      const form = { ...emptyForm, sizePreset: id, weightBand: 15 };
      return doors.findIndex((door) => placeProblems(form, door).length === 0);
    });
    expect(smallest).toEqual([0, 1, 2]);
  });

  test("numbers that match a choice are that choice again, and any others stay typed", () => {
    expect(asPicked({ ...sidesOf("large"), weightKg: "10" })).toEqual({
      sizePreset: "large",
      weightBand: 10,
      lengthCm: "",
      widthCm: "",
      heightCm: "",
      weightKg: "",
    });
    const own = { lengthCm: "30", widthCm: "20", heightCm: "10", weightKg: "2.5" };
    expect(asPicked(own)).toEqual({ ...own, sizePreset: null, weightBand: null });
    expect(WEIGHT_BANDS_KG.at(-1)).toBe(HEAVIEST_PARCEL_KG);
  });

  test("an unanswered size is one thing to put right, and too heavy says what to do", () => {
    expect(problemsIn(emptyForm, ["parcel"])).toMatchObject({
      lengthCm: "book.problem.size",
      weightKg: "book.problem.weightNeeded",
    });
    expect(problemsIn(emptyForm, ["parcel"])).not.toHaveProperty("widthCm");
    const of = (weightKg: string) => problemsIn({ ...emptyForm, weightKg }, ["parcel"]).weightKg;
    expect([of("15"), of("15.5"), of("1000"), of("1,000")]).toEqual([
      undefined,
      "book.problem.tooHeavy",
      "book.problem.tooHeavy",
      "book.problem.weight",
    ]);
  });

  test("a parcel turned on its side still fits, a bigger one does not", () => {
    const form = { ...doorForm, kind: "POINT" as const, place: place("a") };
    const flipped = { ...form, lengthCm: "40", widthCm: "60", heightCm: "40", weightKg: "15" };
    expect(problemsIn(flipped, ["destination"])).toEqual({});
    expect(problemsIn({ ...flipped, heightCm: "41" }, ["destination"])).toEqual({
      place: "book.problem.tooBig",
    });
  });

  test("a remembered collection area alone is not work to lose", () => {
    expect(isStarted({ ...emptyForm, fromArea: "Westlands" })).toBe(false);
    expect(isStarted({ ...emptyForm, name: "A" })).toBe(true);
  });
});

const offered = { payOnDelivery: true };

describe("what is sent", () => {
  test("a price is asked for only when there is enough to price", () => {
    expect(quoteRequestOf({ ...doorForm, toArea: " " })).toBeNull();
    expect(quoteRequestOf({ ...doorForm, weightKg: "x" })).toBeNull();
    expect(quoteRequestOf(doorForm)).toMatchObject({
      fromArea: "Westlands",
      to: { area: "Thika" },
    });
    expect(quoteRequestOf({ ...doorForm, kind: "LOCKER", place: place("b", "small") })).toBeNull();
  });

  test("a locker never carries pay on delivery", () => {
    const form = { ...doorForm, payOnDelivery: "1,500" };
    expect(payOnDeliveryOf(form, offered)).toBe("1500");
    expect(payOnDeliveryOf({ ...form, kind: "LOCKER" }, offered)).toBe("0");
  });

  test("a booking names one destination", () => {
    expect(bookingRequest(doorForm, option, "address-1", offered).destination).toEqual({
      kind: "DOOR",
      id: "address-1",
    });
    expect(() => bookingRequest(doorForm, option, null, offered)).toThrow();
  });
});

describe("a saved recipient changed by someone else", () => {
  const picked = withRecipient(emptyForm, saved);
  const theirs = { ...saved, version: 4, phone: "+254712000999", email: "a@example.com" };
  const mine = { ...picked, phone: "0712 000 555", phoneAgain: "0712 000 555" };

  test("only a field both changed is a clash", () => {
    expect(recipientClashes(mine, theirs)).toEqual(["phone"]);
    expect(recipientClashes({ ...picked, name: "New name" }, theirs)).toEqual([]);
  });

  test("the rest comes from the newest copy", () => {
    const kept = settleRecipient(mine, theirs, () => true);
    expect(kept).toMatchObject({ phone: "0712 000 555", email: "a@example.com" });
    expect(kept.saved?.version).toBe(4);
    expect(settleRecipient(mine, theirs, () => false).phone).toBe("+254712000999");
  });
});

describe("a refusal", () => {
  test("the server's field errors land on the fields of the form", () => {
    const at = (...location: string[]) => ({
      location: ["body", ...location],
      kind: "",
      message: "",
    });
    const problems = fieldProblemsFrom([
      at("recipient", "phone", "number"),
      at("size", "weight_g"),
      at("something", "new"),
    ]);
    expect(problems).toEqual({ phone: "book.problem.phone", weightKg: "book.problem.weight" });
    expect(sectionOf(problems)).toBe("recipient");
  });

  test("a code nobody planned for is not mistaken for a known one", () => {
    expect(refusalFor(unheardOf("constructor"))).toBeNull();
    expect(refusalFor("recipient_must_prepay")?.field).toBe("payOnDelivery");
  });
});
