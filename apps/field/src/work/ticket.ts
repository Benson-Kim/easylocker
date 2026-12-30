import type { HolderRef } from "../offline/wire/holder";
import type { KnownParcel } from "../server/fetchCodes";

/**
 * What one phone shows to the other at a hand-off between a rider and a shop, as a square code.
 * It proves nothing and is no code: it only saves both sides from typing who they are, and gives
 * both records the same number, so that the server can put the two halves together.
 */
export interface Ticket {
  /** `GIVING` lists what is offered. `TAKEN` lists what the other side has put on record. */
  readonly step: "GIVING" | "TAKEN";
  readonly handoverId: string;
  readonly from: HolderRef & { readonly name: string };
  readonly parcels: readonly KnownParcel[];
}

/** More would make a square that a cheap camera cannot read. */
export const MOST_ON_A_TICKET = 10;
const LONGEST_NAME = 40;

const START = "EL1";
const STEPS = { GIVING: "G", TAKEN: "T" } as const;
const KINDS = { RIDER: "R", LOCATION: "L" } as const;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const PLAIN = /[A-Z0-9 .-]/;
const NUMBER = /^\d{13}$/;

/** Only letters that a square code packs tightly. Everything else becomes `%` and its bytes. */
const packed = (words: string) =>
  [...words].map((letter) => (PLAIN.test(letter) ? letter : bytesOf(letter))).join("");

const bytesOf = (letter: string) =>
  [...new TextEncoder().encode(letter)]
    .map((byte) => `%${byte.toString(16).toUpperCase().padStart(2, "0")}`)
    .join("");

function unpacked(text: string): string | null {
  try {
    return decodeURIComponent(text);
  } catch {
    return null;
  }
}

const packId = (id: string) =>
  UUID.test(id) ? id.replaceAll("-", "").toUpperCase() : `$${packed(id)}`;

function unpackId(text: string): string | null {
  if (text.startsWith("$")) return unpacked(text.slice(1));
  if (!/^[0-9A-F]{32}$/.test(text)) return null;
  const hex = text.toLowerCase();
  return [
    hex.slice(0, 8),
    hex.slice(8, 12),
    hex.slice(12, 16),
    hex.slice(16, 20),
    hex.slice(20),
  ].join("-");
}

const keyOf = <Key extends string>(table: Readonly<Record<Key, string>>, value: string) =>
  (Object.keys(table) as Key[]).find((key) => table[key] === value) ?? null;

export function writeTicket(ticket: Ticket): string {
  const { step, handoverId, from, parcels } = ticket;
  if (parcels.length === 0 || parcels.length > MOST_ON_A_TICKET) {
    throw new Error("a ticket holds one to ten parcels");
  }
  const kind = from.kind === "LOCATION" ? KINDS.LOCATION : KINDS.RIDER;
  const name = packed([...from.name].slice(0, LONGEST_NAME).join(""));
  const list = parcels.map(
    ({ trackingNumber, parcelId }) => `${trackingNumber}+${packId(parcelId)}`,
  );
  return [START, STEPS[step], packId(handoverId), kind, packId(from.id), name, ...list].join("/");
}

/** Null for anything that is not a ticket. What it says is a claim until the server has judged it. */
export function readTicket(text: string): Ticket | null {
  const [start, stepCode = "", handover = "", kindCode = "", holder = "", name = "", ...list] =
    text.split("/");
  if (start !== START || list.length === 0 || list.length > MOST_ON_A_TICKET) return null;
  const [step, kind] = [keyOf(STEPS, stepCode), keyOf(KINDS, kindCode)];
  const [handoverId, id, said] = [unpackId(handover), unpackId(holder), unpacked(name)];
  if (step === null || kind === null || !handoverId || !id || said === null) return null;
  const parcels = list.map((entry): KnownParcel | null => {
    const [trackingNumber = "", packedId = ""] = entry.split("+");
    const parcelId = unpackId(packedId);
    return NUMBER.test(trackingNumber) && parcelId ? { trackingNumber, parcelId } : null;
  });
  if (parcels.some((one) => one === null)) return null;
  const from = { kind, id, name: [...said].slice(0, LONGEST_NAME).join("") };
  return { step, handoverId, from, parcels: parcels as readonly KnownParcel[] };
}
