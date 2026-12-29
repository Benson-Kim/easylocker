import { describe, expect, test } from "vitest";

import { samplePermissions } from "../../features/demo/samplePermissions";
import { closedPages, menuEntries, pages } from "./entries";
import { canOpen, isPageId, menuFor } from "./menu";
import { roleLabel, ROLE_KEYS, type RoleKey } from "./roles";

const menuOf = (...roles: RoleKey[]) =>
  menuFor(
    roles.flatMap((role) => samplePermissions[role]),
    closedPages,
  );

describe("menu by role, in the order the boards draw it", () => {
  test.each([
    [
      "seller_admin",
      ["home", "parcels", "book"],
      [
        "payOnDelivery",
        "money",
        "drafts",
        "returns",
        "recipients",
        "notifications",
        "organisation",
      ],
    ],
    ["carrier_dispatcher", ["manifests", "riders", "vehicles"], ["notifications"]],
    [
      "operations",
      ["problems", "parcels", "places"],
      ["approvals", "sellers", "devices", "users", "dashboard", "settings", "notifications"],
    ],
    ["support", ["problems", "parcels", "approvals"], ["devices", "notifications"]],
    ["maintenance", ["places", "notifications"], []],
    ["system_admin", ["places", "approvals", "users"], ["dashboard", "settings", "notifications"]],
    ["finance", ["notifications"], []],
  ] as const)("%s", (role, tabs, more) => {
    expect(menuOf(role)).toEqual({ all: [...tabs, ...more], tabs, more });
  });
});

describe("menu rules", () => {
  test("two roles give the union, each page once", () => {
    const { all } = menuOf("support", "system_admin");
    expect(all).toEqual([
      "problems",
      "parcels",
      "places",
      "approvals",
      "devices",
      "users",
      "dashboard",
      "settings",
      "notifications",
    ]);
  });

  test("a page reached through two permissions appears once, at its first place", () => {
    const { all } = menuOf("carrier_dispatcher", "operations");
    expect(all.filter((page) => page === "manifests")).toHaveLength(1);
    expect(all.indexOf("manifests")).toBeLessThan(all.indexOf("parcels"));
  });

  test("our own staff see no page that the server cannot fill, and the devices of everyone", () => {
    for (const role of ["operations", "support", "finance", "system_admin"] as const) {
      expect(menuOf(role).all.filter((page) => closedPages.includes(page))).toEqual([]);
      expect(menuOf(role).all, role).not.toContain("manifests");
      expect(menuOf(role).all, role).not.toContain("riders");
      expect(menuOf(role).all, role).not.toContain("returns");
    }
    expect(canOpen("devices", ["devices.read"])).toBe(false);
    expect(canOpen("devices", ["devices.read", "approvals.decide"])).toBe(true);
  });

  test("a page without its permission is neither shown nor openable", () => {
    expect(menuOf("seller_staff").all).not.toContain("money");
    expect(canOpen("money", samplePermissions.seller_staff)).toBe(false);
    expect(canOpen("money", samplePermissions.seller_admin)).toBe(true);
  });

  test("only sellers get the pages about booking", () => {
    for (const role of ROLE_KEYS) {
      const isSeller = role.startsWith("seller_");
      expect(menuOf(role).all.includes("home"), role).toBe(isSeller);
      expect(menuOf(role).all.includes("drafts"), role).toBe(isSeller);
    }
  });

  test("whoever may answer payments gets their page, and only a seller's own people the till's", () => {
    expect(menuFor(["parcels.read"]).all).not.toContain("payOnDelivery");
    expect(menuFor(["pay_on_delivery.answer"]).all).toEqual(["payOnDelivery"]);
    expect(menuOf("seller_staff").all).toContain("payOnDelivery");
    expect(menuOf("seller_staff").all).not.toContain("organisation");
    expect(menuOf("operations").all).not.toContain("organisation");
    expect(canOpen("organisation", ["organisations.update"])).toBe(false);
    expect(canOpen("organisation", ["organisations.update", "parcels.book"])).toBe(true);
  });

  test("role names and unknown permissions give nothing", () => {
    expect(menuFor(["system_admin", "everything"]).all).toEqual([]);
  });

  test("every page is in the map, and no entry is there twice", () => {
    expect(new Set(menuEntries.map(({ page }) => page))).toEqual(new Set(Object.keys(pages)));
    const entries = menuEntries.map(({ page, permission }) => `${page} ${permission}`);
    expect(new Set(entries).size).toBe(entries.length);
  });

  test("page ids are checked against the map, not the prototype", () => {
    expect(isPageId("parcels")).toBe(true);
    expect(isPageId("constructor")).toBe(false);
  });

  test("every role has a name and an unknown one is not shown raw", () => {
    expect(ROLE_KEYS).toHaveLength(10);
    expect(roleLabel("toString")).toBe("role.unknown");
  });
});
