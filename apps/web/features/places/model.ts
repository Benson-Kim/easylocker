import { DEFAULT_CURRENCY } from "../../lib/format/defaults";
import type { Money } from "../../lib/format/values";
import {
  type Hours,
  type PlaceDetails,
  type PlaceFilter,
  PLACE_KINDS,
  PLACE_STATUSES,
  type Schedule,
} from "./port";

/** The values come from the address bar, so anything unexpected shows every place. */
export function placeFilterFrom(query: { show?: unknown; kind?: unknown }): PlaceFilter {
  return {
    status: PLACE_STATUSES.find((one) => one === query.show) ?? null,
    kind: PLACE_KINDS.find((one) => one === query.kind) ?? null,
  };
}

export function placesHref({ status, kind }: PlaceFilter): string {
  const query = new URLSearchParams();
  if (status) query.set("show", status);
  if (kind) query.set("kind", kind);
  const text = query.toString();
  return text ? `/places?${text}` : "/places";
}

export const canClose = ({ status }: PlaceDetails) => status === "active" || status === "offline";
export const canOpenPlace = ({ status }: PlaceDetails) =>
  status === "planned" || status === "inactive";
export const canBreak = canClose;

/** Parcels that keep a closing place open. */
export const stillInside = ({ space }: PlaceDetails) =>
  space && space.here + space.evidence + space.reserved;

export type HoursProblem = "empty" | "backwards" | "overlap" | "noDate" | "twice";

const TIME = /^\d{2}:\d{2}$/;
const END_OF_DAY = "24:00";
/** 00:00 as a closing time is the end of the day, on the server too. */
const ending = ({ closes }: Hours) => (closes === "00:00" ? END_OF_DAY : closes);

function hoursProblem(hours: Hours): HoursProblem | null {
  if (!TIME.test(hours.opens) || !TIME.test(hours.closes)) return "empty";
  return hours.opens < ending(hours) ? null : "backwards";
}

/** What is wrong with a schedule, by the day of the week or the place in the list of dates. */
export function scheduleProblems({ weekly, days }: Schedule) {
  const week = new Map<number, HoursProblem>();
  for (let weekday = 0; weekday < 7; weekday += 1) {
    const own = weekly
      .filter((one) => one.weekday === weekday)
      .sort((a, b) => a.opens.localeCompare(b.opens));
    const wrong = own.map(hoursProblem).find((one) => one !== null);
    const overlaps = own.some((one, index) => {
      const next = own[index + 1];
      return next !== undefined && next.opens < ending(one);
    });
    if (wrong) week.set(weekday, wrong);
    else if (overlaps) week.set(weekday, "overlap");
  }
  const dates = new Map<number, HoursProblem>();
  days.forEach(({ date, hours }, index) => {
    const wrong = hours && hoursProblem(hours);
    if (date === "") dates.set(index, "noDate");
    else if (days.findIndex((one) => one.date === date) !== index) dates.set(index, "twice");
    else if (wrong) dates.set(index, wrong);
  });
  return { week, dates, hasAny: week.size + dates.size > 0 };
}

/** An amount as people type it, or null when it is not one. */
export function amountFrom(text: string): Money | null {
  const plain = text.trim().replace(/,(?=\d{3}(?:\D|$))/g, "");
  if (!/^\d{1,10}(?:\.\d{1,2})?$/.test(plain)) return null;
  return { minor: Math.round(Number(plain) * 100), currency: DEFAULT_CURRENCY };
}

export function wholeFrom(text: string, least: number, most: number): number | null {
  const plain = text.trim().replace(/[ ,]/g, "");
  if (!/^\d{1,10}$/.test(plain)) return null;
  const value = Number(plain);
  return value >= least && value <= most ? value : null;
}

const KENYA = { south: -4.9, north: 5.6, west: 33.8, east: 42 } as const;

/** "-0.2833, 36.0667", as map apps copy it. Null outside Kenya, where the two are often swapped. */
export function positionFrom(text: string): { latitude: number; longitude: number } | null {
  const found = /^\s*(-?\d{1,2}(?:\.\d+)?)\s*[,; ]\s*(-?\d{1,3}(?:\.\d+)?)\s*$/.exec(text);
  if (!found) return null;
  const [latitude, longitude] = [Number(found[1]), Number(found[2])];
  const isInKenya =
    latitude >= KENYA.south &&
    latitude <= KENYA.north &&
    longitude >= KENYA.west &&
    longitude <= KENYA.east;
  return isInKenya ? { latitude, longitude } : null;
}
