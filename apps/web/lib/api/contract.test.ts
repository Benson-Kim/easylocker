import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, test } from "vitest";

import { REQUEST_STATUSES } from "../../features/approvals/port";
import { DEVICE_KINDS, HOLD_REASONS } from "../../features/devices/port";
import { PLACE_KINDS, PLACE_STATUSES } from "../../features/places/port";
import { PROBLEM_KINDS, PROBLEM_STATUSES, RULINGS } from "../../features/problems/port";
import { SELLER_STATUSES } from "../../features/sellers/port";
import { staffEn } from "../i18n/staff.en";
import { statusCodes } from "../status/registry";

type Schema = {
  enum?: string[];
  items?: Schema;
  anyOf?: Schema[];
  properties?: Record<string, Schema>;
};
const { components } = JSON.parse(
  readFileSync(
    fileURLToPath(new URL("../../../../packages/contracts/openapi.json", import.meta.url)),
    "utf8",
  ),
) as { components: { schemas: Record<string, Schema> } };
const enumsIn = (schema: Schema | undefined): string[] => [
  ...(schema?.enum ?? []),
  ...(schema?.anyOf ?? []).flatMap(enumsIn),
  ...(schema?.items ? enumsIn(schema.items) : []),
];
const listOf = (name: string, field?: string): string[] => {
  const schema = components.schemas[name];
  const found = field === undefined ? schema : schema?.properties?.[field];
  const list = enumsIn(found);
  if (list.length === 0) throw new Error(`The contract has no list for ${name} ${field ?? ""}`);
  return [...list].sort();
};
const words = Object.keys(staffEn);

/** A list typed here and changed there would show a real answer as an unknown one. */
describe("what the portal knows is what the server sends", () => {
  test.each([
    ["the kinds of problems", PROBLEM_KINDS, listOf("ExceptionKind")],
    ["how far a problem is", PROBLEM_STATUSES, listOf("ExceptionStatus")],
    ["how a problem ends", RULINGS, listOf("Ruling")],
    ["the kinds of places", PLACE_KINDS, listOf("LocationKind")],
    ["how a place is", PLACE_STATUSES, listOf("LocationStatus")],
    ["how a seller is", SELLER_STATUSES, listOf("OrganisationStatus")],
    ["the kinds of devices", DEVICE_KINDS, listOf("DeviceKind")],
    ["why a device is on hold", [...HOLD_REASONS, "LEFT"], listOf("SuspensionReason")],
    [
      "how far a request is",
      REQUEST_STATUSES,
      [...new Set([...listOf("ApprovalStatus"), ...listOf("StaffRequestStatus")])].sort(),
    ],
  ])("%s", (_, known, sent) => {
    expect([...known].sort()).toEqual(sent);
  });

  test("every state of a parcel, and Unknown, has its own words", () => {
    expect(
      statusCodes("parcel")
        .filter((code) => code !== "UNKNOWN")
        .sort(),
    ).toEqual(listOf("ParcelView", "status"));
  });

  test("every mark on a record has words", () => {
    for (const flag of listOf("ReportedEventView", "flags"))
      expect(words).toContain(`problem.flag.${flag}`);
  });
});
