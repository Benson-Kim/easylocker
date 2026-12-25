import { describe, expect, test } from "vitest";

import { hasProblems, problemsIn, SECTIONS } from "../booking/model";
import { inLocker } from "../demo/sampleParcels";
import { formLike, likeHref } from "./model";

describe("another booking like an older one", () => {
  const door = {
    ...inLocker,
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
      lengthCm: "30",
      heightCm: "15",
      weightKg: "2.5",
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

  test("a place is chosen again, because it may be full by now", () => {
    const form = formLike(inLocker);
    expect(form).toMatchObject({ kind: "LOCKER", place: null });
    expect(hasProblems(problemsIn(form, ["destination"]))).toBe(true);
  });

  test("the address carries only the id of the parcel", () => {
    expect(likeHref("p 1")).toBe("/book?like=p+1");
  });
});
