import { describe, expect, test } from "vitest";

import { type Draft, newDraft, type Unfinished } from "./drafts";
import { openingOf } from "./opening";
import { doorForm, quoteOf } from "./testing";

let made = 0;
const draft = (more: Partial<Draft> = {}): Draft => ({
  ...newDraft(() => `key-${(made += 1)}`, 1, doorForm),
  ...more,
});
const attempt = {
  request: {} as NonNullable<Draft["attempt"]>["request"],
  price: quoteOf().options[0]?.total ?? { minor: 0, currency: "KES" },
  confirmedAt: 5,
};
const unfinished = (one: Draft): Unfinished => ({ draft: one, step: "destination", changedAt: 2 });

describe("what the booking page starts with", () => {
  test("nothing unfinished: what was asked for", () => {
    const wanted = draft();
    expect(openingOf({ unfinished: null, drafts: [], wanted: null, step: "recipient" })).toEqual({
      kind: "open",
      draft: null,
      step: "recipient",
    });
    expect(openingOf({ unfinished: null, drafts: [wanted], wanted, step: "review" })).toMatchObject(
      { draft: wanted, step: "review" },
    );
  });

  test("a question before anything else takes the place of unfinished work", () => {
    const half = unfinished(draft());
    for (const wanted of [null, draft()]) {
      expect(openingOf({ unfinished: half, drafts: [], wanted, step: "recipient" })).toMatchObject({
        kind: "ask",
        unfinished: half,
        isStoredToo: false,
        otherwise: { draft: wanted },
      });
    }
  });

  test("the same draft goes on with its newest changes, without a question", () => {
    const stored = draft();
    const changed = { ...stored, form: { ...stored.form, name: "Changed" } };
    expect(
      openingOf({
        unfinished: unfinished(changed),
        drafts: [stored],
        wanted: stored,
        step: "recipient",
      }),
    ).toEqual({ kind: "open", draft: changed, step: "destination" });
  });

  test("a form that was sent opens as that attempt, never as a form to send again", () => {
    const typed = draft();
    const sent = { ...typed, attempt };
    const facts = { unfinished: unfinished(typed), drafts: [sent], step: "recipient" } as const;
    expect(openingOf({ ...facts, wanted: null })).toMatchObject({ kind: "open", draft: sent });
    expect(openingOf({ ...facts, wanted: draft() })).toMatchObject({ draft: sent });
    const other = draft();
    expect(openingOf({ ...facts, drafts: [sent, other], wanted: other })).toMatchObject({
      kind: "open",
      draft: other,
    });
  });

  test("a form that was refused goes on with its new key", () => {
    const typed = draft();
    const refused = {
      ...typed,
      key: "new-key",
      refusal: { code: "conflict", reference: null } as const,
    };
    expect(
      openingOf({
        unfinished: unfinished(typed),
        drafts: [refused],
        wanted: null,
        step: "recipient",
      }),
    ).toMatchObject({ kind: "ask", unfinished: { draft: refused }, isStoredToo: true });
  });
});
