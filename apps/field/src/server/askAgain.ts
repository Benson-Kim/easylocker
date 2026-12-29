import type { LaterEventResult } from "@easylocker/contracts";

import type { Clock, Signer } from "../offline/ports";
import { SIGNATURE_HEADER, signRequest } from "../offline/wire/deviceRequest";
import type { AppRecords } from "../work/appRecords";
import { keepOutcome } from "../work/outcomes";
import type { Asking } from "../work/parcelBook";
import { type ApiClient, isNoSuchAddress, question } from "./apiClient";

export type AskedAgain =
  | "HEARD"
  /** It was asked a short while ago. */
  | "NOT_YET"
  | "NO_NETWORK"
  | "NOT_AVAILABLE"
  | "REFUSED";

/** How far this phone has heard, for one log. It is kept, because the app can close at any page. */
interface Heard {
  readonly sinceMs: number | null;
  /** A list that was not read to its end. */
  readonly rest: { readonly throughMs: number; readonly after: number } | null;
}

interface Asked {
  readonly deviceId: string;
  readonly atMs: number;
  /** The server said to wait, or does not know this question. */
  readonly notBeforeMs: number;
  /** Asked about at once, and once. */
  readonly inDoubt?: string | null;
  readonly heard: Readonly<Record<string, Heard>>;
}

const ASKED = "asked_again";
const MINUTE = 60_000;
export const SOON_MS = 2 * MINUTE;
export const AT_REST_MS = 30 * MINUTE;
const AFTER_A_NO_MS = 6 * 60 * MINUTE;
/** What changes at all changes soon after the record, so a question about an old one can wait. */
const PATIENCE = 5;
const MOST_PAGES = 20;

function gapMs({ openSinceMs }: Asking, nowMs: number): number {
  if (openSinceMs === null) return AT_REST_MS;
  return Math.min(AT_REST_MS, Math.max(SOON_MS, (nowMs - openSinceMs) / PATIENCE));
}

/** A clock that was put back must not keep the phone from asking for days. */
const isOver = (atMs: number, gap: number, nowMs: number) => nowMs < atMs || nowMs - atMs >= gap;

const outcomeOf = (result: LaterEventResult, log: string | undefined) => ({
  sequence: result.sequence,
  outcome: result.outcome,
  reason: result.reason,
  ...(log === undefined ? {} : { log }),
  later: {
    awaitsOtherSide: result.awaits_other_side,
    correctedAtMs: result.corrected_at_ms,
    withYou: result.with_you,
  },
});

/**
 * Asks what became of the records that the server has already. One small question covers all of
 * them: what changed since the last answer. It is put off as long as nothing presses, because each
 * one costs the rider data and battery.
 */
export async function askAgain(options: {
  readonly api: ApiClient;
  readonly deviceId: string;
  readonly signer: Signer;
  readonly records: AppRecords;
  readonly clock: Clock;
  readonly asking: Asking;
  readonly isWanted: boolean;
}): Promise<AskedAgain> {
  const { api, deviceId, signer, records, clock, asking, isWanted } = options;
  const nowMs = clock.nowMs();
  const kept = await records.read<Asked>("app_state", ASKED);
  let asked: Asked =
    kept?.deviceId === deviceId
      ? kept
      : { deviceId, atMs: 0, notBeforeMs: 0, heard: kept?.heard ?? {} };
  const mustWait = asked.notBeforeMs > nowMs && asked.atMs <= nowMs;
  const isNewDoubt = asking.inDoubt !== null && asking.inDoubt !== asked.inDoubt;
  const isDue = isWanted || isNewDoubt || isOver(asked.atMs, gapMs(asking, nowMs), nowMs);
  if (mustWait || !isDue) return "NOT_YET";

  console.log("GO", JSON.stringify([asked, asking, nowMs]));
  const keep = (change: Partial<Asked>) => {
    asked = { ...asked, ...change };
    return records.write("app_state", ASKED, asked);
  };
  for (const logOf of [deviceId, ...asking.logs.filter((log) => log !== deviceId)]) {
    const log = logOf === deviceId ? undefined : logOf;
    let heard = asked.heard[logOf] ?? { sinceMs: null, rest: null };
    for (let page = 0; page < MOST_PAGES; page += 1) {
      const sent = question("POST /device-outcomes", {
        device_id: deviceId,
        log_of: logOf,
        changed_since_ms: heard.sinceMs,
        after: heard.rest?.after ?? 0,
      });
      const headers = { [SIGNATURE_HEADER]: await signRequest("outcomes", sent.body, signer) };
      const answer = await api.send({ ...sent, headers, isAnonymous: true });
      console.log("ASKED", JSON.stringify(answer).slice(0, 700));
      if (answer.state === "NO_ANSWER") return "NO_NETWORK";
      if (answer.state === "PROBLEM") {
        if (log !== undefined && answer.problem.code === "not_your_log") break;
        const isMissing = isNoSuchAddress(answer.problem);
        const waitMs = answer.retryAfterMs || (isMissing ? AFTER_A_NO_MS : AT_REST_MS);
        await keep({ atMs: nowMs, notBeforeMs: nowMs + waitMs });
        return isMissing ? "NOT_AVAILABLE" : "REFUSED";
      }
      const { results, through_ms: throughMs, next_after: after } = answer.body;
      const until = heard.rest?.throughMs ?? throughMs;
      const next: Heard =
        after === null
          ? { sinceMs: until, rest: null }
          : { sinceMs: heard.sinceMs, rest: { throughMs: until, after } };
      const all = { ...asked, heard: { ...asked.heard, [logOf]: next } };
      await records.within(async (tx) => {
        for (const result of results) await keepOutcome(tx, outcomeOf(result, log));
        await tx.put("app_state", ASKED, JSON.stringify(all));
      });
      [asked, heard] = [all, next];
      if (after === null) break;
    }
  }
  await keep({ atMs: nowMs, notBeforeMs: 0, inDoubt: asking.inDoubt });
  return "HEARD";
}
