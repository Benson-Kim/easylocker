import { positionText } from "@easylocker/rules";

import { sha256Hex, toHex } from "./crypto";
import type { RandomSource, RecordTransaction } from "./ports";
import { emptyOut, POSITIONS, sequenceKey } from "./records";
import type { JsonObject } from "./wire/envelope";
import type { Position } from "./wire/payloads";

/** What travels beside a signed event, so that it can be deleted there and here. */
export type SaltedPosition = Position & { readonly salt: string };

const SALT_BYTES = 16;

export interface TakenApart {
  readonly payload: JsonObject;
  readonly spot: SaltedPosition | null;
}

type Placed = { readonly position: Position | null } & JsonObject;

const isPlaced = (value: unknown): value is Placed =>
  typeof value === "object" && value !== null && "position" in value;

/** A record that says where it was made signs a hash of that. Any other stays as it is. */
export function takeApart(payload: JsonObject, random: RandomSource): TakenApart {
  if (isPlaced(payload.visit)) {
    const { signed, spot } = hashed(payload.visit, random);
    return { payload: { ...payload, visit: signed }, spot };
  }
  if (!isPlaced(payload)) return { payload, spot: null };
  const { signed, spot } = hashed(payload, random);
  return { payload: signed, spot };
}

function hashed({ position, ...rest }: Placed, random: RandomSource) {
  if (position === null) return { signed: { ...rest, position_hash: null }, spot: null };
  const spot = { ...position, salt: toHex(random.bytes(SALT_BYTES)) };
  return { signed: { ...rest, position_hash: hashOf(spot) }, spot };
}

function hashOf({ lat_e7: latE7, lon_e7: lonE7, accuracy_m: accuracyM, salt }: SaltedPosition) {
  return sha256Hex(new TextEncoder().encode(positionText({ latE7, lonE7, accuracyM, salt })));
}

/** The same record in the form that was stored. Without its position nobody can compare that part. */
export function asStored(draft: JsonObject, stored: JsonObject, spot: SaltedPosition | null) {
  const visit = (part: JsonObject) => part.visit as JsonObject | undefined;
  const inner = visit(draft);
  const kept = visit(stored);
  if (inner !== undefined && kept !== undefined)
    return { ...draft, visit: match(inner, kept, spot) };
  return match(draft, stored, spot);
}

function match(draft: JsonObject, stored: JsonObject, spot: SaltedPosition | null): JsonObject {
  if (!isPlaced(draft) || !("position_hash" in stored)) return draft;
  const { position, ...rest } = draft;
  if (position === null) return { ...rest, position_hash: null };
  if (spot === null) return { ...rest, position_hash: stored.position_hash ?? null };
  return { ...rest, position_hash: hashOf({ ...position, salt: spot.salt }) };
}

export async function keepSpot(tx: RecordTransaction, sequence: number, spot: SaltedPosition) {
  await tx.put(POSITIONS, sequenceKey(sequence), JSON.stringify(spot));
}

export async function readSpot(
  tx: RecordTransaction,
  sequence: number,
): Promise<SaltedPosition | null> {
  const stored = await tx.get(POSITIONS, sequenceKey(sequence));
  return stored === null ? null : (JSON.parse(stored) as SaltedPosition);
}

/** The server has them now, so the phone keeps them no longer. */
export async function forgetSpots(tx: RecordTransaction, first: number, last: number) {
  for (let sequence = first; sequence <= last; sequence += 1) {
    await tx.delete(POSITIONS, sequenceKey(sequence));
  }
}

export const forgetEverySpot = (tx: RecordTransaction) => emptyOut(tx, POSITIONS);
