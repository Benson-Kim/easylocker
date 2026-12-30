import { describe, expect, test } from "vitest";

import { hasProblems, problemsIn, SECTIONS } from "../booking/model";
import { booked, inLocker, kes } from "../demo/sampleParcels";
import { formLike, likeHref } from "./model";

describe("another booking like an older one", () => {
  const door = {
    ...inLocker,
    payOnDelivery: kes(2_400),
    destination: {
      kind: "DOOR" as const,
      name: "House 14",
      address: { text: "House 14", landmark: "Blue gate", area: "Eldoret" },
      place: null,
    },
  };

  test("copies what was typed, in the units it is typed in", () => {
    expect(formLike(door)).toMatchObject({
      name: "Achieng Odhiambo",
      phone: "+254700000412",
      sizePreset: "medium",
      weightBand: 5,
      lengthCm: "",
      weightKg: "",
      declaredValue: "2400",
      payOnDelivery: "2400",
      toArea: "Eldoret",
      address: "House 14",
      service: null,
    });
  });

  test("asks again for what has to be true each time", () => {
    const problems = problemsIn(formLike(door), SECTIONS);
    expect(Object.keys(problems).sort()).toEqual([
      "acceptsRule",
      "fromArea",
      "refusedGoods",
      "service",
    ]);
  });

  test("no sample parcel in a locker has an amount to collect, because none can be paid there", () => {
    const samples = [inLocker, booked].filter(({ destination }) => destination?.kind === "LOCKER");
    expect(samples.length).toBeGreaterThan(0);
    expect(samples.map(({ payOnDelivery }) => payOnDelivery)).toEqual(samples.map(() => null));
  });

  test("a place is chosen again, because it may be full by now", () => {
    const form = formLike(inLocker);
    expect(form).toMatchObject({ kind: "LOCKER", place: null });
    expect(hasProblems(problemsIn(form, ["destination"]))).toBe(true);
  });

  test("the address carries only the id of the parcel", () => {
    expect(likeHref("p 1")).toBe("/book?like=p+1");
  });
});
