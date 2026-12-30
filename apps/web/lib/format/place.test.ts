import { describe, expect, test } from "vitest";

import { placeLine } from "./place";

describe("a place in one line", () => {
  test.each([
    [["Pickup point", "Nakuru", "Nakuru"], "Pickup point, Nakuru"],
    [["Mama Njeri Shop, Nakuru", "nakuru "], "Mama Njeri Shop, Nakuru"],
    [["Pickup point Nakuru", "Nakuru"], "Pickup point Nakuru"],
    [["Nakuru Road 4", "Nakuru"], "Nakuru Road 4, Nakuru"],
    [["Nairobi", "Kimathi Street, Nairobi", "Blue gate"], "Nairobi, Kimathi Street, Blue gate"],
    [["House 12", "12"], "House 12, 12"],
    [[null, undefined, " ", "Kapsoya"], "Kapsoya"],
  ])("%j", (parts, line) => {
    expect(placeLine(...parts)).toBe(line);
  });
});
