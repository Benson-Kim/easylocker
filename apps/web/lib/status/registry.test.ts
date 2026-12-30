import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, test } from "vitest";

import { en } from "../i18n/en";
import { tone } from "../../theme/tokens";
import { STATUS_DOMAINS, statusCodes, type StatusDomain, statusEntry } from "./registry";

const stateMachines = readFileSync(
  fileURLToPath(new URL("../../../../docs/domain/state-machines.md", import.meta.url)),
  "utf8",
);

const CODE = /[A-Z]+(?:_[A-Z]+)*/g;

function section(heading: string): string {
  const [, rest = ""] = stateMachines.split(new RegExp(`^## \\d+\\. ${heading}.*$`, "m"));
  return rest.split(/^## /m)[0] ?? "";
}

function codesIn(markdown: string): string[] {
  return [...markdown.matchAll(/`([^`]+)`/g)].flatMap(([, code = ""]) => code.match(CODE) ?? []);
}

/** The From and To columns of a transition table. */
function tableCodes(heading: string): Set<string> {
  const rows = section(heading)
    .split("\n")
    .filter((line) => line.startsWith("|"))
    .map((line) => line.split("|").map((cell) => cell.trim()));
  const [header = []] = rows;
  const columns = [header.indexOf("From"), header.indexOf("To")];
  return new Set(rows.slice(2).flatMap((row) => columns.flatMap((at) => codesIn(row[at] ?? ""))));
}

const documented: [StatusDomain, Set<string>][] = [
  ["parcel", tableCodes("Parcel$")],
  ["payment", tableCodes("Payment")],
  ["payOnDelivery", tableCodes("Pay-on-delivery record")],
  ["location", tableCodes("Location")],
  ["case", new Set(codesIn(section("Case and claim").split("\n\n")[1] ?? ""))],
  ["custodyException", new Set(codesIn(section("Custody exception").split(". ")[0] ?? ""))],
];

describe("status registry", () => {
  test.each(documented)("%s covers every code in the domain docs", (domain, codes) => {
    expect(codes.size).toBeGreaterThan(3);
    expect(statusCodes(domain)).toEqual(expect.arrayContaining([...codes]));
  });

  test("adds only Unknown to the codes in the domain docs", () => {
    const extra = documented.map(([domain, codes]) => [
      domain,
      statusCodes(domain).filter((code) => !codes.has(code)),
    ]);
    expect(Object.fromEntries(extra)).toEqual({
      parcel: ["UNKNOWN"],
      payment: [],
      payOnDelivery: [],
      location: ["UNKNOWN"],
      custodyException: [],
      case: [],
    });
  });

  test.each(STATUS_DOMAINS)("%s has a tone and words for every code", (domain) => {
    for (const code of statusCodes(domain)) {
      const entry = statusEntry(domain, code);
      expect(tone).toHaveProperty(entry.tone);
      expect(en).toHaveProperty([entry.label]);
      expect(en).toHaveProperty([entry.meaning]);
    }
  });

  test.each(["BRAND_NEW_CODE", "", "constructor", "__proto__", "paid"])(
    "shows Unknown for the code %j",
    (code) => {
      for (const domain of STATUS_DOMAINS) {
        expect(statusEntry(domain, code)).toMatchObject({
          tone: "unknown",
          label: "status.unknown.label",
        });
      }
    },
  );

  test("a timed-out or unknown payment never looks failed", () => {
    expect(statusEntry("payment", "UNKNOWN").tone).toBe("unknown");
    expect(statusEntry("payment", "EXPIRED").tone).toBe("attention");
  });
});
