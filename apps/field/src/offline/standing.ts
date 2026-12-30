import type { DeviceStatus } from "@easylocker/rules";

import { OfflineError } from "./errors";
import type { RecordTransaction } from "./ports";
import { readState, writeState } from "./records";

/** The last two mean that this storage is a copy or was restored from one. */
export type StopReason = "REVOKED" | "SERVER_KNOWS_MORE" | "SERVER_HOLDS_ANOTHER_EVENT";

/** What the server last said about this device and its log. */
export interface Standing {
  readonly acknowledgedThrough: number;
  readonly status: DeviceStatus;
  readonly stopped: StopReason | null;
  /** Device clock minus server time, when that is more than the skew allowance. */
  readonly clockOffsetMs: number | null;
}

export const NEW_STANDING: Standing = {
  acknowledgedThrough: 0,
  status: "ACTIVE",
  stopped: null,
  clockOffsetMs: null,
};

/** A revoked device still sends what it wrote before. The other stops end sending too. */
export function mayStillSend({ stopped }: Standing): boolean {
  return stopped === null || stopped === "REVOKED";
}

export async function readStanding(tx: RecordTransaction): Promise<Standing> {
  return (await readState<Standing>(tx, "standing")) ?? NEW_STANDING;
}

export function writeStanding(tx: RecordTransaction, standing: Standing): Promise<void> {
  return writeState(tx, "standing", standing);
}

export async function requireMayRecord(tx: RecordTransaction): Promise<Standing> {
  const standing = await readStanding(tx);
  if (standing.stopped !== null) {
    throw new OfflineError("DEVICE_STOPPED", "this device was told to stop recording");
  }
  return standing;
}

export async function requireMayRelease(tx: RecordTransaction): Promise<void> {
  const { status } = await requireMayRecord(tx);
  if (status !== "ACTIVE") {
    throw new OfflineError("DEVICE_NOT_ACTIVE", "this device may not check codes now");
  }
}
