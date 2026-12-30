import { describe, expect, test } from "vitest";

import { holdsPhone, withoutPhones } from "./phonesInText";

describe("a phone number inside a text", () => {
  test.each([
    ["Blue gate, call 0712 000 419", "Blue gate"],
    ["Blue gate, call: +254-712-000-419, third floor", "Blue gate, third floor"],
    ["Call 0712000419 at the gate", "at the gate"],
    ["Geti la bluu, piga simu 0712 000 419", "Geti la bluu"],
    ["Kapsoya (tel. 0112 000 419)", "Kapsoya"],
    ["House 14, 0712000419, 0733000419", "House 14"],
    ["0712.000.419 Achieng", "Achieng"],
    ["House 14, WhatsApp +44 20 7946 0958", "House 14"],
    ["0712000419", ""],
  ])("%s leaves %s", (text, left) => {
    expect(holdsPhone(text)).toBe(true);
    expect(withoutPhones(text)).toBe(left);
    expect(holdsPhone(left)).toBe(false);
  });

  test.each([
    "House 14, Kapsoya",
    "P.O. Box 30100-00100, Eldoret",
    "Block 12, door 4, next to the call centre",
    "Plot 1234/567, opposite Total, 2nd floor",
    "Simu House, room 7",
    "Achieng Odhiambo",
  ])("%s stays as it is", (text) => {
    expect(holdsPhone(text)).toBe(false);
    expect(withoutPhones(text)).toBe(text);
  });
});
