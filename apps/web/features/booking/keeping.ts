import type { Draft } from "./drafts";
import type { BookingForm } from "./model";

const HOUR_MS = 60 * 60_000;
export const DAY_MS = 24 * HOUR_MS;

/** How long this device keeps what was never sent. A phone may be shared, so neither is for ever. */
export const UNFINISHED_LIFE_MS = 24 * HOUR_MS;
export const DRAFT_LIFE_MS = 7 * DAY_MS;

/** What a person has to vouch for each time, so it is asked again and never kept. */
export function keptForm(form: BookingForm): BookingForm {
  return { ...form, phoneAgain: "", refusedGoods: null, acceptsRule: false };
}

/** When a draft is deleted. Null for one that was sent, which stays until its outcome is known. */
export function draftEndsAt({ attempt, savedAt }: Draft): number | null {
  return attempt ? null : savedAt + DRAFT_LIFE_MS;
}
