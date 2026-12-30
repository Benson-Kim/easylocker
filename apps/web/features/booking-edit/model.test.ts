import { describe, expect, test } from "vitest";

import { createTranslator } from "../../lib/i18n/translate";
import {
  type BookingEdit,
  type BookingValues,
  changedOnlyByMe,
  conflictingFields,
  describeEditor,
  reloadDiscardingMine,
  reloadKeepingChoices,
} from "./model";

const base: BookingValues = { recipientPhone: "0700 000 400", riderNote: "" };

function edit(mine: Partial<BookingValues>, theirs: Partial<BookingValues>): BookingEdit {
  return {
    base: { version: 3, values: base },
    draft: { ...base, ...mine },
    saved: {
      version: 4,
      values: { ...base, ...theirs },
      savedAt: 0,
      savedBy: { kind: "colleague", name: "Samuel Njoroge" },
    },
  };
}

const clash = edit(
  { recipientPhone: "0700 000 412", riderNote: "Call at the gate" },
  { recipientPhone: "0700 000 421" },
);

describe("conflict choices", () => {
  test("asks only about fields both sides changed differently", () => {
    expect(conflictingFields(clash)).toEqual(["recipientPhone"]);
    expect(changedOnlyByMe(clash)).toEqual(["riderNote"]);
    expect(conflictingFields(edit({ riderNote: "Same" }, { riderNote: "Same" }))).toEqual([]);
    expect(conflictingFields(edit({}, { riderNote: "Theirs" }))).toEqual([]);
  });

  test("keeping mine starts from their version", () => {
    expect(reloadKeepingChoices(clash, { recipientPhone: "mine" })).toEqual({
      version: 4,
      values: { recipientPhone: "0700 000 412", riderNote: "Call at the gate" },
    });
  });

  test("taking theirs still keeps what only I changed", () => {
    expect(reloadKeepingChoices(clash, { recipientPhone: "theirs" }).values).toEqual({
      recipientPhone: "0700 000 421",
      riderNote: "Call at the gate",
    });
  });

  test("a field only they changed is never overwritten", () => {
    const theirsOnly = edit({ recipientPhone: "0700 000 412" }, { riderNote: "Theirs" });
    expect(reloadKeepingChoices(theirsOnly, {}).values).toEqual({
      recipientPhone: "0700 000 412",
      riderNote: "Theirs",
    });
  });

  test("removing what I typed gives exactly their version", () => {
    expect(reloadDiscardingMine(clash)).toEqual({ version: 4, values: clash.saved.values });
  });

  test("someone from another organisation is named by role only", () => {
    const words = createTranslator("en");
    const outsider = {
      kind: "otherOrganisation",
      role: "operations",
      organisationName: "Mwendo Carriers",
    } as const;
    expect(describeEditor(outsider, words)).toBe("Operations at Mwendo Carriers");
  });
});
