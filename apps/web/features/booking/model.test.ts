import { describe, expect, test } from "vitest";

import {
  bookingRequest,
  emptyForm,
  isStarted,
  payOnDeliveryOf,
  PRESET_IDS,
  presetOf,
  presets,
  problemsIn,
  quoteRequestOf,
  recipientClashes,
  SECTIONS,
  settleRecipient,
  sizeOf,
  withRecipient,
} from "./model";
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
      "heightCm",
      "lengthCm",
      "name",
      "phone",
      "refusedGoods",
      "service",
      "toArea",
      "weightKg",
      "widthCm",
    ]);
  });

  test("the second phone number has to be the same number, however it is written", () => {
    const again = (phoneAgain: string) => problemsIn({ ...doorForm, phoneAgain }, ["recipient"]);
    expect(again("+254712000111")).toEqual({});
    expect(again("0712 000 112")).toEqual({ phoneAgain: "book.problem.phoneAgain" });
  });

  test.each(PRESET_IDS)("the %s preset is a size of its own", (id) => {
    const form = { ...emptyForm, ...presets[id] };
    expect(sizeOf(form)).not.toBeNull();
    expect(presetOf(form)).toBe(id);
  });

  test("a parcel turned on its side still fits, a bigger one does not", () => {
    const form = { ...doorForm, kind: "POINT" as const, place: place("a") };
    const flipped = { ...form, lengthCm: "40", widthCm: "60", heightCm: "40", weightKg: "20" };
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
    expect(payOnDeliveryOf(form)).toBe("1500");
    expect(payOnDeliveryOf({ ...form, kind: "LOCKER" })).toBe("0");
  });

  test("a booking names one destination", () => {
    expect(bookingRequest(doorForm, option, "address-1").destination).toEqual({
      kind: "DOOR",
      id: "address-1",
    });
    expect(() => bookingRequest(doorForm, option, null)).toThrow();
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
    expect(refusalFor("constructor")).toBeNull();
    expect(refusalFor("recipient_must_prepay")?.field).toBe("payOnDelivery");
  });
});
