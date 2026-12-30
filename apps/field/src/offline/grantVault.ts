import type { VerifierState, VerifierStateStore } from "@easylocker/rules";

import { OfflineError } from "./errors";
import type { DurableStore, RecordTransaction, SignatureVerifier } from "./ports";
import { everyRecord, GRANTS, readState, writeState } from "./records";
import { requireMayRecord } from "./standing";
import { type GrantRecord, isGrantBatchSignedBy, parseGrantBatch } from "./wire/grantBatch";

/** The grant is null once it was revoked, so that its verifier does not stay on the phone. */
interface HeldGrant {
  readonly grant: GrantRecord | null;
  readonly expiresAtMs: number;
  readonly usedBySequence: number | null;
}

interface GrantFeed {
  readonly batchSequence: number;
}

async function readGrant(tx: RecordTransaction, grantId: string): Promise<HeldGrant | null> {
  const stored = await tx.get(GRANTS, grantId);
  return stored === null ? null : (JSON.parse(stored) as HeldGrant);
}

function writeGrant(tx: RecordTransaction, grantId: string, held: HeldGrant): Promise<void> {
  return tx.put(GRANTS, grantId, JSON.stringify(held));
}

async function disarm(tx: RecordTransaction, grantId: string): Promise<void> {
  const held = await readGrant(tx, grantId);
  if (held !== null) await writeGrant(tx, grantId, { ...held, grant: null });
}

export async function disarmAll(tx: RecordTransaction): Promise<void> {
  for await (const { key } of everyRecord(tx, GRANTS)) await disarm(tx, key);
}

export async function requireArmed(tx: RecordTransaction, grantId: string): Promise<GrantRecord> {
  const grant = (await readGrant(tx, grantId))?.grant ?? null;
  if (grant === null) {
    throw new OfflineError("GRANT_NOT_ARMED", "no code for this parcel is held on this device");
  }
  return grant;
}

/** The hand-over this device recorded with the grant's code, if any. */
export async function sequenceThatUsed(
  tx: RecordTransaction,
  grantId: string,
): Promise<number | null> {
  return (await readGrant(tx, grantId))?.usedBySequence ?? null;
}

export async function markUsed(
  tx: RecordTransaction,
  grantId: string,
  sequence: number,
): Promise<void> {
  const held = await readGrant(tx, grantId);
  if (held !== null) await writeGrant(tx, grantId, { ...held, usedBySequence: sequence });
}

/** The shared rule's state, saved as part of the caller's transaction. */
export function verifierStateIn(tx: RecordTransaction): VerifierStateStore {
  return {
    load: () => readState<VerifierState>(tx, "codes"),
    save: (state) => writeState(tx, "codes", state),
  };
}

/**
 * Forget what a clock that ran ahead left behind. Without this, every code would keep reading as
 * expired after the clock was put right.
 */
export async function correctLatestTimeSeen(
  tx: RecordTransaction,
  serverTimeMs: number,
  skewMs: number,
): Promise<void> {
  const codes = await readState<VerifierState>(tx, "codes");
  if (codes === null || codes.lastSeenMs <= serverTimeMs + skewMs) return;
  await writeState(tx, "codes", { ...codes, lastSeenMs: serverTimeMs });
}

export interface GrantVaultOptions {
  readonly deviceId: string;
  readonly platform: SignatureVerifier;
  readonly store: DurableStore;
}

/** Verifiers pushed by the platform. */
export class GrantVault {
  constructor(private readonly options: GrantVaultOptions) {}

  /** Store a batch and return the highest batch number held. A repeat changes nothing. */
  accept(message: unknown): Promise<number> {
    const { deviceId, platform, store } = this.options;
    const batch = parseGrantBatch(message);
    if (batch?.device_id !== deviceId || !isGrantBatchSignedBy(batch, platform)) {
      const refusal = "the grant batch is not for this device or not genuine";
      return Promise.reject(new OfflineError("BATCH_REFUSED", refusal));
    }
    return store.transaction(async (tx) => {
      await requireMayRecord(tx);
      const held = (await readState<GrantFeed>(tx, "grant_feed"))?.batchSequence ?? 0;
      if (batch.batch_sequence <= held) return held;
      if (batch.batch_sequence !== held + 1) {
        throw new OfflineError("BATCH_MISSING", "an earlier grant batch is missing");
      }
      for (const grant of batch.arm) {
        const usedBySequence = await sequenceThatUsed(tx, grant.grant_id);
        const expiresAtMs = grant.expires_at_ms;
        await writeGrant(tx, grant.grant_id, { grant, expiresAtMs, usedBySequence });
      }
      for (const grantId of batch.revoke) await disarm(tx, grantId);
      await writeState(tx, "grant_feed", { batchSequence: batch.batch_sequence });
      return batch.batch_sequence;
    });
  }

  /** Without verifiers, for lists on a screen. */
  armed(): Promise<readonly Omit<GrantRecord, "verifier">[]> {
    return this.options.store.transaction(async (tx) => {
      const grants: Omit<GrantRecord, "verifier">[] = [];
      for await (const { value } of everyRecord(tx, GRANTS)) {
        const { grant } = JSON.parse(value) as HeldGrant;
        if (grant === null) continue;
        const { verifier, ...shown } = grant;
        void verifier;
        grants.push(shown);
      }
      return grants;
    });
  }

  /** How many wrong codes this phone will still take for a grant. Null when it holds none. */
  triesLeft(grantId: string): Promise<number | null> {
    return this.options.store.transaction(async (tx) => {
      const grant = (await readGrant(tx, grantId))?.grant ?? null;
      if (grant === null) return null;
      const codes = await readState<VerifierState>(tx, "codes");
      const { failedAttempts = 0 } = codes?.uses[grantId] ?? {};
      return Math.max(0, grant.attempt_limit - failedAttempts);
    });
  }

  /** The number of the last message applied, which the server is told when the phone asks again. */
  heldThrough(): Promise<number> {
    return this.options.store.transaction(
      async (tx) => (await readState<GrantFeed>(tx, "grant_feed"))?.batchSequence ?? 0,
    );
  }

  /** Delete grants that expired before the given server time, with their attempt counts. */
  forget(expiredBeforeMs: number): Promise<void> {
    return this.options.store.transaction(async (tx) => {
      const old: string[] = [];
      for await (const { key, value } of everyRecord(tx, GRANTS)) {
        if ((JSON.parse(value) as HeldGrant).expiresAtMs < expiredBeforeMs) old.push(key);
      }
      if (old.length === 0) return;
      for (const grantId of old) await tx.delete(GRANTS, grantId);
      const codes = await readState<VerifierState>(tx, "codes");
      if (codes === null) return;
      const uses = Object.entries(codes.uses).filter(([grantId]) => !old.includes(grantId));
      await writeState(tx, "codes", { ...codes, uses: Object.fromEntries(uses) });
    });
  }
}
