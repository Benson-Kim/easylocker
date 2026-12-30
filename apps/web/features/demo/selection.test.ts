import { describe, expect, test } from "vitest";

import { parseTrackingNumber } from "@easylocker/rules";
import { isDemoEnabled } from "../../lib/demoAccess";
import { formatReference } from "../../lib/format/reference";
import { createTimeFormat } from "../../lib/format/values";
import { parcelRow } from "../parcels/model";
import { createTranslator } from "../../lib/i18n/translate";
import {
  DEMO_TIME_ZONE,
  samplePages,
  samplePayment,
  sampleSession,
  sampleSync,
} from "./sampleData";
import { DEMO_SCREEN_IDS, demoScreens } from "./screens";
import { parseSelection, previewHref, resolveInPreview } from "./selection";

describe("demo address", () => {
  test("anything unexpected falls back to the first screen", () => {
    expect(parseSelection({ state: "nope", person: ["a"], place: "javascript:alert(1)" })).toEqual({
      screen: null,
      scenario: "ready",
      person: "seller",
      organisation: null,
      place: null,
    });
    expect(sampleSession("seller", "someone-elses").currentOrganisationId).toBe("njeri-fabrics");
  });

  test("survives a round trip", () => {
    const selection = parseSelection({
      state: "offline",
      person: "twoRoles",
      organisation: "operator",
      place: "claims",
    });
    const query = Object.fromEntries(
      new URL(previewHref(selection), "http://localhost").searchParams,
    );
    expect(parseSelection(query)).toEqual(selection);
  });

  test("every screen draws every state it lists, and an unknown state falls back to the first", () => {
    for (const id of DEMO_SCREEN_IDS) {
      const [first = ""] = Object.keys(demoScreens[id].states);
      expect(parseSelection({ screen: id, state: "nope" }).screen).toEqual({ id, state: first });
    }
    const list = parseSelection({ screen: "A2", state: "offline" });
    expect(resolveInPreview(list, "/parcels")).toContain("state=offline");
    expect(parseSelection({ screen: "nope" }).screen).toBeNull();
  });

  test("links stay inside the preview, and being offline stays true between pages", () => {
    const offline = parseSelection({ state: "offline" });
    expect(resolveInPreview(offline, "/money")).toContain("state=offline");
    expect(resolveInPreview(offline, "/parcels/sample-1")).toContain("screen=A3");
    expect(resolveInPreview(parseSelection({ state: "error" }), "/money")).toContain("state=ready");
  });

  test("an address that means something else to other people does not lead to a seller's page", () => {
    const seller = parseSelection({ screen: "A3" });
    expect(resolveInPreview(seller, "/cases/new")).toContain("screen=C6");
    const support = parseSelection({ screen: "A3", person: "support" });
    expect(resolveInPreview(support, "/cases")).not.toContain("screen=C6");
  });

  test("is closed in production unless asked for", () => {
    expect(isDemoEnabled({ NODE_ENV: "development" })).toBe(true);
    expect(isDemoEnabled({ NODE_ENV: "production" })).toBe(false);
    expect(isDemoEnabled({ NODE_ENV: "production", WEB_DEMO: "on" })).toBe(true);
  });
});

describe("sample data follows the real rules", () => {
  test("tracking numbers pass the check digit and references use the alphabet", () => {
    for (const { trackingNumber } of samplePages.fresh.parcels) {
      expect(parseTrackingNumber(trackingNumber)).toBe(trackingNumber);
    }
    for (const reference of [samplePayment.reference, sampleSync.refused.refused.reference]) {
      expect(formatReference(reference)).toHaveLength(9);
    }
  });

  test("an unconfirmed hand-off shows Unknown, not the last known place", () => {
    const parcel = samplePages.fresh.parcels.find((row) => row.deliveryUnconfirmed);
    expect(
      parcel && parcelRow(parcel, createTranslator("en"), createTimeFormat("en", DEMO_TIME_ZONE)),
    ).toMatchObject({
      status: { domain: "parcel", code: "UNKNOWN" },
      note: "No delivery result yet",
    });
  });
});
