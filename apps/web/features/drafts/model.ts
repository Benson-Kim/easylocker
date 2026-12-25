import type { TimeFormat } from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import { DAY_MS, draftEndsAt } from "../booking/keeping";
import { type Draft, draftState, isKeySpent } from "../booking/drafts";
import { explanationOf } from "../booking/refusals";
import { destinationWords } from "../booking/review";

type Words = Pick<Translator, "t" | "plural">;

export type DraftAction = "send" | "ask" | "edit" | "delete";

export interface DraftRow {
  key: string;
  recipient: string;
  destination: string;
  savedAt: string;
  isLastDay: boolean;
  /** When it goes if nobody sends it. Null for one that has been sent. */
  endsOn: string | null;
  /** A code of the status words for what is not sent yet. */
  status: "NOT_SENT" | "SENDING" | "NO_REPLY" | "REFUSED";
  reason: string;
  reference: string | null;
  /** The first one is what the person most likely wants. */
  actions: readonly DraftAction[];
  editHref: string;
  sendHref: string;
}

export interface DraftFacts {
  sending: string | null;
  now: number;
}

function hrefOf(draftId: string, more: Record<string, string> = {}): string {
  return `/book?${new URLSearchParams({ draft: draftId, ...more })}`;
}

function standingOf(draft: Draft, { sending, now }: DraftFacts, words: Words, format: TimeFormat) {
  const { t, plural } = words;
  if (draft.id === sending) {
    return { status: "SENDING", reason: t("drafts.sending"), actions: [] } as const;
  }
  switch (draftState(draft)) {
    case "noReply":
      return isKeySpent(draft, now)
        ? ({ status: "NO_REPLY", reason: t("book.noReply.tooOld"), actions: ["delete"] } as const)
        : ({ status: "NO_REPLY", reason: t("drafts.noReply"), actions: ["ask"] } as const);
    case "refused": {
      const why = draft.refusal && explanationOf(draft.refusal, { t, format });
      return {
        status: "REFUSED",
        reason: why ?? t("book.refused.unknown"),
        actions: ["edit", "delete"],
      } as const;
    }
    case "needsPrice": {
      const days = Math.floor((now - draft.savedAt) / DAY_MS);
      return {
        status: "NOT_SENT",
        reason: days > 0 ? plural("drafts.old", days) : t("drafts.waiting"),
        actions: ["send", "edit", "delete"],
      } as const;
    }
  }
}

export function draftRow(
  draft: Draft,
  facts: DraftFacts,
  words: Words,
  format: TimeFormat,
): DraftRow {
  const { t } = words;
  const { form, savedAt, id } = draft;
  const time = format.time(savedAt);
  const endsAt = draftEndsAt(draft);
  return {
    key: id,
    recipient: form.name.trim() || t("parcels.unsent.noName"),
    destination: destinationWords(form, { t }),
    savedAt: format.isSameDay(savedAt, facts.now)
      ? t("drafts.savedToday", { time })
      : t("drafts.savedOn", { date: format.date(savedAt), time }),
    isLastDay: endsAt !== null && endsAt - facts.now <= DAY_MS,
    endsOn:
      endsAt === null
        ? null
        : t("drafts.endsOn", { date: format.date(endsAt), time: format.time(endsAt) }),
    reference: draft.refusal?.reference ?? null,
    editHref: hrefOf(id),
    sendHref: hrefOf(id, { step: "review" }),
    ...standingOf(draft, facts, words, format),
  };
}

/** Newest first, because that is the one someone has just made. */
export function draftRows(
  drafts: readonly Draft[],
  facts: DraftFacts,
  words: Words,
  format: TimeFormat,
): DraftRow[] {
  return [...drafts]
    .sort((a, b) => b.savedAt - a.savedAt)
    .map((draft) => draftRow(draft, facts, words, format));
}
