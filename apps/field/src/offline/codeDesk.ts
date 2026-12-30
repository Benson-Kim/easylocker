import {
  type CodeEntry,
  type GrantPurpose,
  HandoverCodeChecker,
  type KeypadLimit,
  type VerifyOutcome,
} from "@easylocker/rules";

import { nobleHmacSha256 } from "./crypto";
import { OfflineError } from "./errors";
import type { EventLog } from "./eventLog";
import { markUsed, requireArmed, sequenceThatUsed, verifierStateIn } from "./grantVault";
import type { Clock, DurableStore, RecordTransaction } from "./ports";
import { requireMayRelease } from "./standing";
import type { DeviceEvent } from "./wire/deviceEvent";
import { type GrantRecord, toArmedGrant } from "./wire/grantBatch";
import { serverReads } from "./records";
import {
  type Circumstances,
  type TakenBy,
  WHO_TOOK_IT,
  type FieldEventKind,
  isPayloadOf,
  type Movement,
  NO_CIRCUMSTANCES,
  type Payloads,
} from "./wire/payloads";

const MOVEMENT_OF_PURPOSE: Readonly<Partial<Record<GrantPurpose, FieldEventKind>>> = {
  COLLECT: "COLLECT",
  TRANSFER: "TRANSFER",
  HANDOVER: "HANDOVER",
  RETURN: "RETURN_HANDOVER",
};

/** The rule wants a limit for keypads. A phone knows the parcel, so it is never reached. */
const UNUSED_KEYPAD_LIMIT: KeypadLimit = { maxMisses: 1, lockoutMs: 1 };

export interface CodeCheck {
  readonly grantId: string;
  readonly entry: CodeEntry;
  readonly idempotencyKey: string;
  readonly circumstances?: Circumstances;
  /** Left out of the record when nobody was asked, or when the server cannot read it. */
  readonly takenBy?: TakenBy | null;
}

export interface CodeResult {
  readonly outcome: VerifyOutcome;
  /** The hand-over when accepted, otherwise the record of the refusal. */
  readonly event: DeviceEvent;
  /** The hand-over this device already recorded with the same code. */
  readonly usedBySequence: number | null;
}

export interface CodeDeskOptions {
  readonly verifierKey: Uint8Array;
  readonly store: DurableStore;
  readonly clock: Clock;
  readonly log: EventLog;
}

/** Checks a code and records what it proves. Both are stored, or neither is. */
export class CodeDesk {
  constructor(private readonly options: CodeDeskOptions) {}

  check(request: CodeCheck): Promise<CodeResult> {
    return this.options.store.transaction(async (tx) => {
      const { log } = this.options;
      const { idempotencyKey } = request;
      const earlier = await log.findByKey(tx, idempotencyKey);
      if (earlier !== null) return this.resultOf(tx, earlier, request.grantId);

      await requireMayRelease(tx);
      const grant = await requireArmed(tx, request.grantId);
      const kind = MOVEMENT_OF_PURPOSE[grant.purpose];
      if (kind === undefined || grant.compartment_id !== null) {
        throw new OfflineError("GRANT_NOT_ARMED", "this code is not for a hand-over by a person");
      }
      const outcome = await this.verify(tx, grant, request.entry);
      if (outcome !== "ACCEPTED") {
        const payload: Payloads["CODE_REJECTED"] = { reason: outcome, grant_id: grant.grant_id };
        const refusal = { kind: "CODE_REJECTED", payload, idempotencyKey };
        const event = await log.appendWithin(tx, refusal);
        return this.resultOf(tx, event, request.grantId);
      }
      const movement = provenMovement(grant, request.circumstances ?? NO_CIRCUMSTANCES);
      const { takenBy = null } = request;
      const says = kind === "HANDOVER" && takenBy !== null && (await serverReads(tx, WHO_TOOK_IT));
      const payload = says ? { ...movement, taken_by: takenBy } : movement;
      if (!isPayloadOf(kind, payload)) {
        throw new OfflineError("BAD_PAYLOAD", "the position or evidence is not usable");
      }
      const event = await log.appendWithin(tx, { kind, payload, idempotencyKey });
      await markUsed(tx, grant.grant_id, event.sequence);
      return { outcome, event, usedBySequence: event.sequence };
    });
  }

  private async verify(
    tx: RecordTransaction,
    grant: GrantRecord,
    entry: CodeEntry,
  ): Promise<VerifyOutcome> {
    const { verifierKey, clock } = this.options;
    const checker = new HandoverCodeChecker({
      deviceKey: verifierKey,
      store: verifierStateIn(tx),
      nowMs: () => clock.nowMs(),
      keypadLimit: UNUSED_KEYPAD_LIMIT,
      hmac: nobleHmacSha256,
    });
    return (await checker.check(toArmedGrant(grant), entry)).outcome;
  }

  private async resultOf(
    tx: RecordTransaction,
    event: DeviceEvent,
    grantId: string,
  ): Promise<CodeResult> {
    if (event.payload["grant_id"] !== grantId) {
      throw new OfflineError("KEY_REUSED", "this idempotency key belongs to another record");
    }
    if (event.kind !== "CODE_REJECTED") {
      return { outcome: "ACCEPTED", event, usedBySequence: event.sequence };
    }
    const { reason } = event.payload as Payloads["CODE_REJECTED"];
    const usedBySequence = reason === "ALREADY_USED" ? await sequenceThatUsed(tx, grantId) : null;
    return { outcome: reason, event, usedBySequence };
  }
}

function provenMovement(grant: GrantRecord, circumstances: Circumstances): Movement {
  return {
    parcel_id: grant.parcel_id,
    leg_id: grant.leg_id,
    from_holder: grant.from_holder,
    to_holder: grant.to_holder,
    handover_id: grant.handover_id,
    grant_id: grant.grant_id,
    position: circumstances.position,
    distance_to_place_m: circumstances.distance_to_place_m,
    evidence_refs: circumstances.evidence_refs,
  };
}
