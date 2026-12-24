import { OfflineError } from "./errors";
import type { EventLog } from "./eventLog";
import type { DeviceEvent } from "./wire/deviceEvent";
import { type FieldEventKind, isPayloadOf, type Payloads } from "./wire/payloads";

/** These need a code, so only `CodeDesk` writes them. */
type ProvenKind = "HANDOVER" | "RETURN_HANDOVER" | "CODE_REJECTED";
export type RecordableKind = Exclude<FieldEventKind, ProvenKind>;

const PROVEN_KINDS: ReadonlySet<string> = new Set<ProvenKind>([
  "HANDOVER",
  "RETURN_HANDOVER",
  "CODE_REJECTED",
]);

export interface FieldRecord<Kind extends RecordableKind = RecordableKind> {
  readonly kind: Kind;
  readonly payload: Payloads[Kind];
  /** Created with the form and kept until the form is done. */
  readonly idempotencyKey: string;
  /** Allowed on `MANUAL` only: when the hand-off on paper took place. */
  readonly occurredAtMs?: number;
}

/** Records what happened without a code. Resolves once the event is on disk. */
export class Recorder {
  constructor(private readonly log: EventLog) {}

  async record<Kind extends RecordableKind>(entry: FieldRecord<Kind>): Promise<DeviceEvent> {
    const { kind, payload } = entry;
    if (PROVEN_KINDS.has(kind)) {
      throw new OfflineError("KIND_NOT_ALLOWED", "this hand-over needs a checked code");
    }
    if (!isPayloadOf(kind, payload)) {
      throw new OfflineError("BAD_PAYLOAD", "the record is incomplete or has the wrong shape");
    }
    if ("grant_id" in payload && payload.grant_id !== null) {
      throw new OfflineError("KIND_NOT_ALLOWED", "only a checked code can name a grant");
    }
    if (entry.occurredAtMs !== undefined && kind !== "MANUAL") {
      throw new OfflineError("BAD_TIME", "only an entry copied from paper can carry its own time");
    }
    return this.log.append(entry);
  }
}
