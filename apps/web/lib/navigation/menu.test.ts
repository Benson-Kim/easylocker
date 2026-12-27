import { describe, expect, test } from "vitest";

import { samplePermissions } from "../../features/demo/samplePermissions";
import { closedPages, menuEntries, pages } from "./entries";
import { canOpen, isPageId, menuFor } from "./menu";
import { roleLabel, ROLE_KEYS, type RoleKey } from "./roles";

const menuOf = (...roles: RoleKey[]) => menuFor(roles.flatMap((role) => samplePermissions[role]));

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
        "team",
        "account",
      ],
    ],
    [
      "carrier_dispatcher",
      ["manifests", "parcels", "riders"],
      ["vehicles", "notifications", "account"],
    ],
    [
      "operations",
      ["problems", "parcels", "places"],
      ["dashboard", "manifests", "notifications", "account"],
    ],
    ["support", ["cases", "parcels", "claims"], ["notifications", "account"]],
    [
      "finance",
      ["payments", "refunds", "invoices"],
      ["statements", "claims", "contracts", "notifications", "account"],
    ],
    ["system_admin", ["users", "compliance", "audit"], ["settings", "notifications", "account"]],
  ] as const)("%s", (role, tabs, more) => {
    expect(menuOf(role)).toEqual({ all: [...tabs, ...more], tabs, more });
  });
});

describe("menu rules", () => {
  test("two roles give the union, each page once", () => {
    const { all } = menuOf("support", "finance");
    expect(all).toEqual([
      "cases",
      "parcels",
      "payments",
      "refunds",
      "invoices",
      "statements",
      "claims",
      "contracts",
      "notifications",
      "account",
    ]);
  });

  test("a page reached through two permissions appears once, at its first place", () => {
    const { all } = menuOf("carrier_dispatcher", "operations");
    expect(all.filter((page) => page === "manifests")).toHaveLength(1);
    expect(all.indexOf("manifests")).toBeLessThan(all.indexOf("parcels"));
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
    expect(menuFor(["pay_on_delivery.answer"]).all).toEqual(["payOnDelivery", "account"]);
    expect(menuOf("seller_staff").all).toContain("payOnDelivery");
    expect(menuOf("seller_staff").all).not.toContain("organisation");
    expect(menuOf("operations").all).not.toContain("organisation");
    expect(canOpen("organisation", ["organisations.update"])).toBe(false);
    expect(canOpen("organisation", ["organisations.update", "parcels.book"])).toBe(true);
  });

  test("role names and unknown permissions give nothing but one's own account", () => {
    expect(menuFor(["system_admin", "everything"]).all).toEqual(["account"]);
  });

  test("a seller's administrator gets the team, and our own staff the users", () => {
    const people = ["users.read", "users.manage"];
    expect(menuFor([...people, "parcels.book"]).all).toContain("team");
    expect(menuFor([...people, "parcels.book"]).all).not.toContain("users");
    expect(menuFor(people).all).toContain("users");
    expect(menuFor(people).all).not.toContain("team");
    expect(menuOf("seller_staff").all).not.toContain("team");
  });

  test("a page this deployment does not have is in nobody's menu", () => {
    const { all, tabs } = menuFor(samplePermissions.seller_admin, closedPages);
    expect(closedPages).toContain("money");
    expect(all).not.toContain("money");
    expect(tabs).toHaveLength(3);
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
