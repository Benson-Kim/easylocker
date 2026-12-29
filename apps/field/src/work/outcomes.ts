import type { SyncTransport } from "../offline/ports";
import { sequenceKey } from "../offline/records";
import type { AppRecords } from "./appRecords";

/** What the server said about one record when it took it. */
export interface Outcome {
  readonly sequence: number;
  readonly outcome: string;
  readonly reason: string | null;
  /** The device that signed the record, when its key was lost here. */
  readonly log?: string;
}

function outcomesIn(body: unknown): readonly Outcome[] {
  const results = (body as { results?: unknown } | null)?.results;
  if (!Array.isArray(results)) return [];
  return results.flatMap((result: Partial<Outcome> | null) => {
    if (!Number.isSafeInteger(result?.sequence) || typeof result?.outcome !== "string") return [];
    const reason = typeof result.reason === "string" ? result.reason : null;
    return [{ sequence: Number(result.sequence), outcome: result.outcome, reason }];
  });
}

/**
 * Keeps what the server says about each record. The core moves its own mark whatever happens here,
 * so a full disk costs an explanation and never a hand-over.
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
            await tx.put("app_outcomes", sequenceKey(outcome.sequence), JSON.stringify(outcome));
          }
        })
        .catch(() => undefined);
      return answer;
    },
  };
}
