import { DETAILS, KEVIN, MARY, ROSE } from "../preview/sample/shop";
import type { Person } from "../src/server/session";
import type { ParcelDetail } from "../src/work/shopPorts";
import { writeTicket } from "../src/work/ticket";
import type { Job, JobParcel, Notice, Shift, Work } from "../src/work/ports";
import * as sample from "../preview/sample/work";

const DAY = 86_400_000;
const NAIROBI = 3 * 3_600_000;
const dayOf = (ms: number) => Math.floor((ms + NAIROBI) / DAY);

/** The sample day, moved to today. Every field that holds a time ends in `Ms`. */
function moved<Value>(value: Value, byMs: number, name = ""): Value {
  if (typeof value === "number") return (name.endsWith("Ms") ? value + byMs : value) as Value;
  if (Array.isArray(value)) return value.map((item: unknown) => moved(item, byMs)) as Value;
  if (typeof value !== "object" || value === null) return value;
  const fields = Object.entries(value).map(([key, item]) => [key, moved(item, byMs, key)]);
  return Object.fromEntries(fields) as Value;
}

const one = (job: Job): JobParcel => {
  const [parcel] = job.parcels;
  if (parcel === undefined) throw new Error("a sample job has a parcel");
  return parcel;
};

const HERS = [one(sample.peter), one(sample.brian)];

/** What the server of the demo knows from the records that reached it. */
export interface Progress {
  readonly collected: ReadonlySet<string>;
  readonly ended: ReadonlySet<string>;
}

/**
 * Two parcels wait at one seller. One buyer has nothing to pay and the other pays the seller at the
 * door, so both ways through a delivery can be walked.
 */
export function demoWork(nowMs: number, { collected, ended }: Progress): Work {
  const jobs: Job[] = [sample.peter, sample.brian].filter((job) => !ended.has(one(job).parcelId));
  const atSeller = HERS.filter(({ parcelId }) => !collected.has(parcelId));
  if (atSeller.length > 0) jobs.unshift({ ...sample.njeri, parcels: atSeller });
  return moved({ jobs, offers: [], blocked: null } satisfies Work, byDays(nowMs));
}

export const demoShift = (nowMs: number): Shift => moved(sample.shift, byDays(nowMs));
export const demoNotices = (nowMs: number): readonly Notice[] =>
  moved(sample.notices, byDays(nowMs));

const byDays = (nowMs: number) => (dayOf(nowMs) - dayOf(sample.NOW)) * DAY;

export const LABELS = HERS.map(({ parcelId, trackingNumber }, index) => ({
  parcelId,
  trackingNumber,
  person: [sample.peter, sample.brian][index]?.person ?? "",
}));

export const PAYS_SELLER: ReadonlySet<string> = new Set([one(sample.brian).parcelId]);

/** Whoever signs in with one of these numbers works at the shop. Everyone else is the rider. */
export const SHOP_NUMBERS = { "118": "0700 000 118", "402": "0700 000 402" } as const;
export const atShop = (ending: string): Person | null =>
  [MARY, ROSE].find((person) => person.ending === ending) ?? null;

/** What the shop is told about the sample parcels that have not reached their buyers. */
export const demoDetails = (nowMs: number, { ended }: Progress): readonly ParcelDetail[] =>
  moved(DETAILS, byDays(nowMs)).filter(({ parcelId }) => !ended.has(parcelId));

/** The square of a rider who brings both parcels, for someone who tries the shop with one phone. */
export const RIDERS_SQUARE = writeTicket({
  step: "GIVING",
  handoverId: "11111111-1111-4111-8111-111111111111",
  from: KEVIN,
  parcels: LABELS.map(({ parcelId, trackingNumber }) => ({ parcelId, trackingNumber })),
});
