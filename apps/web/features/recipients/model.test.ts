import { describe, expect, test } from "vitest";

import {
  changedParts,
  clashingParts,
  emptyForm,
  formOf,
  newRecipient,
  problemsIn,
  recipientChange,
  settled,
} from "./model";
import type { SavedRecipient } from "./port";

const saved: SavedRecipient = {
  id: "r1",
  version: 3,
  name: "Achieng Odhiambo",
  phone: "+254712000111",
  email: null,
  address: { area: "Thika", text: "House 4", landmark: null },
};
const areas = ["Thika", "Nairobi CBD"];
const form = formOf(saved);

describe("what is wrong with the form", () => {
  test("a name and a phone number, typed twice, are enough", () => {
    const typed = { ...emptyForm, name: "A", phone: "0712 000 111", phoneAgain: "+254712000111" };
    expect(problemsIn(typed, areas)).toEqual({});
    expect(Object.keys(problemsIn(emptyForm, areas))).toEqual(["name", "phone"]);
    expect(problemsIn({ ...typed, phoneAgain: "0712 000 112" }, areas)).toHaveProperty(
      "phoneAgain",
    );
  });

  test("an address is all or nothing, in an area we serve", () => {
    expect(problemsIn({ ...form, area: "", address: "", landmark: "Gate" }, areas)).toEqual({
      area: "book.problem.toArea",
      address: "book.problem.address",
    });
    expect(problemsIn({ ...form, area: "Atlantis" }, areas)).toEqual({
      area: "book.problem.unknownArea",
    });
    expect(problemsIn({ ...form, area: "Atlantis" }, null)).toEqual({});
  });
});

describe("what is sent", () => {
  test("the area goes by its own name, and an empty address as none", () => {
    expect(newRecipient({ ...form, area: " nairobi  cbd " }, areas).address?.area).toBe(
      "Nairobi CBD",
    );
    const without = { ...form, area: "", address: "", landmark: "" };
    expect(newRecipient(without, areas).address).toBeNull();
    expect(recipientChange(without, saved, areas)).toEqual({ id: "r1", version: 3, address: null });
  });

  test("only what changed, and the same phone written another way is no change", () => {
    expect(changedParts({ ...form, phone: "0712 000 111" }, saved)).toEqual([]);
    expect(recipientChange({ ...form, name: "Achieng O." }, saved, areas)).toEqual({
      id: "r1",
      version: 3,
      name: "Achieng O.",
    });
  });
});

describe("a colleague changed it meanwhile", () => {
  const theirs = { ...saved, version: 4, phone: "+254712000999", email: "a@example.com" };
  const mine = { ...form, name: "Achieng O.", phone: "0712 000 222", phoneAgain: "0712 000 222" };

  test("only what both changed has to be chosen", () => {
    expect(clashingParts(mine, saved, theirs)).toEqual(["phone"]);
  });

  test("keeping mine takes their other changes over", () => {
    expect(settled(mine, saved, theirs, () => true)).toMatchObject({
      name: "Achieng O.",
      phone: "0712 000 222",
      email: "a@example.com",
    });
    expect(settled(mine, saved, theirs, () => false)).toMatchObject({
      name: "Achieng O.",
      phone: "+254712000999",
      phoneAgain: "+254712000999",
    });
  });
});
