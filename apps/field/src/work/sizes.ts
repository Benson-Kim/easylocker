import { parcelFits, type ParcelSize } from "@easylocker/rules";

export type Thing = "BOOK" | "SHOEBOX" | "CRATE" | "SUITCASE";

/** Only the outside counts here. What it weighs is asked in its own words. */
const outside = (lengthMm: number, widthMm: number, heightMm: number): ParcelSize => ({
  lengthMm,
  widthMm,
  heightMm,
  weightG: 1,
});

/** Things that everyone has held, smallest first, each with the most that is still "about so big". */
export const THINGS: readonly { readonly name: Thing; readonly upTo: ParcelSize }[] = [
  { name: "BOOK", upTo: outside(320, 250, 50) },
  { name: "SHOEBOX", upTo: outside(350, 250, 150) },
  { name: "CRATE", upTo: outside(480, 350, 300) },
  { name: "SUITCASE", upTo: outside(750, 500, 350) },
];

const placeOf = (thing: Thing) => THINGS.findIndex(({ name }) => name === thing);

/** The smallest thing that the booked size goes into. */
export function thingFor(booked: ParcelSize): Thing {
  const { lengthMm, widthMm, heightMm } = booked;
  const wanted = outside(lengthMm, widthMm, heightMm);
  return THINGS.find(({ upTo }) => parcelFits(wanted, upTo))?.name ?? "SUITCASE";
}

/** A glance is enough while the parcel looks no bigger than was booked. Otherwise a tape decides. */
export function mustMeasure(seen: Thing, booked: ParcelSize): boolean {
  return placeOf(seen) > placeOf(thingFor(booked));
}

const FLOUR_G = 2_000;

/** Bags of maize flour are 2 kg everywhere, and everyone has carried them. */
export const inBagsOfFlour = (weightG: number) => Math.max(1, Math.round(weightG / FLOUR_G));
