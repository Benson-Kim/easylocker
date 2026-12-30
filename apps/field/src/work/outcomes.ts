import type { LaterEventResult, SentEventResult } from "@easylocker/contracts";

import type { RecordTransaction, SyncTransport } from "../offline/ports";
import { sequenceKey } from "../offline/records";
import { type AppRecords, readIn } from "./appRecords";

/** Every word for what became of a record. A later server may still send another one. */
export type Became = LaterEventResult["outcome"];

/** What the server said about one record: when it took it, and when this phone asked again. */
export interface Outcome extends Pick<SentEventResult, "outcome" | "reason"> {
  readonly sequence: number;
  /** The device that signed the record, when its key was lost here. */
  readonly log?: string;
  /** Only after asking. Before that a word is the first one and may not be the last. */
  readonly later?: {
    readonly awaitsOtherSide: boolean;
    readonly correctedAtMs: number | null;
    /** Whether the parcel is on record with whom this phone speaks for. */
    readonly withYou: boolean | null;
  };
}

export const outcomeKey = (sequence: number, log: string | undefined) =>
  log === undefined ? sequenceKey(sequence) : `${log}/${sequenceKey(sequence)}`;

export const keepOutcome = (tx: RecordTransaction, outcome: Outcome) =>
  tx.put("app_outcomes", outcomeKey(outcome.sequence, outcome.log), JSON.stringify(outcome));

function outcomesIn(body: unknown): readonly Outcome[] {
  const results = (body as { results?: unknown } | null)?.results;
  if (!Array.isArray(results)) return [];
  return results.flatMap((result: Partial<SentEventResult> | null) => {
    if (!Number.isSafeInteger(result?.sequence) || typeof result?.outcome !== "string") return [];
    const reason = result.reason ?? null;
    return [{ sequence: Number(result.sequence), outcome: result.outcome, reason }];
  });
}

/**
 * Keeps what the server says about each record. The core moves its own mark whatever happens here,
 * so a full disk costs an explanation and never a hand-over. That the server has a record already
 * is no news about one that this phone has asked about.
 */
export function keepingOutcomes(
  inner: SyncTransport,
  records: () => AppRecords | null,
): SyncTransport {
  return {
    async exchange(batch, signal) {
      const answer = await inner.exchange(batch, signal);
      const outcomes = outcomesIn(answer.body);
      await records()
        ?.within(async (tx) => {
          for (const outcome of outcomes) {
            const key = outcomeKey(outcome.sequence, undefined);
            const known = await readIn<Outcome>(tx, "app_outcomes", key);
            if (outcome.outcome !== "DUPLICATE" || known === null) await keepOutcome(tx, outcome);
          }
        })
        .catch(() => undefined);
      return answer;
    },
  };
}
