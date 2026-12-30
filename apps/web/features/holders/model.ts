import type { Words } from "../../components/staff/words";
import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import { startOfDay } from "../../lib/format/days";
import { hasEnded } from "../../lib/status/parcelStates";
import type { Handoff, ParcelDetails } from "../parcel-detail/port";
import type { OurWord } from "../problems/port";
import type { Choice, Holder, HolderKind } from "./port";

const MINUTE = 60_000;

/** Whom the record can go to from each holder. A delivery is not undone this way. */
const CORRECTED_BETWEEN: Readonly<Record<string, readonly HolderKind[]>> = {
  SELLER: ["LOCATION", "RIDER"],
  RIDER: ["LOCATION", "RIDER", "SELLER", "RECIPIENT"],
  LOCATION: ["LOCATION", "RIDER", "SELLER", "RECIPIENT"],
};

/** Who has it by the record. The seller until somebody takes it. */
export const holderKind = ({ handoffs }: ParcelDetails) => handoffs.at(-1)?.to.kind ?? "SELLER";

/** The kinds of holders that can be written down now. Empty when this is not the way. */
export function correctableTo(parcel: ParcelDetails): readonly HolderKind[] {
  return hasEnded(parcel.status) ? [] : (CORRECTED_BETWEEN[holderKind(parcel)] ?? []);
}

/** Our staff wrote that the recipient has it, the recipient says no, and it is still on record. */
export const isDeniedAndStands = (word: OurWord | null) =>
  word !== null && word.said !== null && !word.isUndone;

/** The states in which the way of a parcel can be given to somebody. */
const CARRIED = new Set([
  "BOOKED",
  "READY",
  "IN_TRANSIT",
  "AT_HUB",
  "EXPIRED",
  "RETURNING",
  "IN_CUSTODY",
]);
export const canGiveToRider = ({ status }: ParcelDetails) => CARRIED.has(status);

/** At the shop or in the locker where its recipient collects it. */
export const isWaiting = ({ status }: ParcelDetails) =>
  status === "AT_POINT" || status === "IN_LOCKER";

/** On its way, so that somebody may well ask why it cannot go back. */
const UNDER_WAY = new Set(["IN_TRANSIT", "OUT_FOR_DELIVERY", "AT_HUB", "AT_POINT", "IN_LOCKER"]);
export const isUnderWay = ({ status }: ParcelDetails) => UNDER_WAY.has(status);

/** The moment that a day and a time of the clock name in Nairobi. Null when one is missing. */
export function momentOf(day: string, time: string): number | null {
  const start = startOfDay(day, DEFAULT_TIME_ZONE);
  const clock = /^([01]\d|2[0-3]):([0-5]\d)/.exec(time);
  if (start === null || !clock) return null;
  return start + (Number(clock[1]) * 60 + Number(clock[2])) * MINUTE;
}

/** The newest hand-over that nobody doubts. Nothing true about now can be from before it. */
export const lastCertain = ({ handoffs }: ParcelDetails): Handoff | null =>
  handoffs.filter(({ isUnconfirmed }) => !isUnconfirmed).at(-1) ?? null;

/** A time is typed to the minute and recorded to the second, so the same minute is not earlier. */
export const notBefore = (at: number, start: number) =>
  at <= start && start - at < MINUTE ? start + 1 : at;

const isTwin = (one: Choice, all: readonly Choice[]) =>
  all.some(({ id, name, detail }) => id !== one.id && name === one.name && detail === one.detail);

export function choiceWords(one: Choice, all: readonly Choice[], { t }: Pick<Words, "t">): string {
  const name = one.name || t("holder.unnamed");
  const isSaid = one.detail !== null && name.toLowerCase().includes(one.detail.toLowerCase());
  const known = one.detail && !isSaid ? t("holder.named", { name, detail: one.detail }) : name;
  return isTwin(one, all) && one.phoneEnd
    ? t("holder.toldApart", { name: known, digits: one.phoneEnd })
    : known;
}

/** A side of a correction in words. Riders are named only when somebody looked them up. */
export function sideWords(
  { kind, id }: Holder,
  names: Readonly<Record<string, Choice>>,
  words: Pick<Words, "t">,
): string {
  const { t } = words;
  if (kind === "RECIPIENT") return t("party.recipient");
  const known = names[id];
  if (known?.name) return choiceWords(known, [], words);
  if (kind === "SELLER") return t("party.seller");
  return t(kind === "RIDER" ? "holder.riderUnnamed" : "holder.placeUnnamed");
}
