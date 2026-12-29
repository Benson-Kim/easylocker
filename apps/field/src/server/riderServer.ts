import type { Clock } from "../offline/ports";
import { type Answer, answered, NOT_AVAILABLE } from "../work/answer";
import { type KeptVisit, LACKS, VISIT_PAYS, type VisitsPort, type VisitTerms } from "../work/ports";
import type { ApiClient, ApiRequest } from "./apiClient";
import { answerOf } from "./places";

interface VisitItem {
  readonly id: string;
  readonly parcel_id: string;
  readonly reason: string;
  readonly arrived_at: string | null;
  readonly ended_at: string;
  readonly waited_ms: number | null;
  readonly calls: number | null;
  readonly distance_m: number | null;
  readonly pay: string | null;
  readonly paid_with: string | null;
  readonly missing: readonly string[] | null;
  readonly decided_at: string | null;
  readonly decided_because: string | null;
}

interface TermsView {
  readonly wait_ms: number;
  readonly calls: number;
  readonly seller_answer_ms: number;
  readonly near_m: number;
}

export const MOST_VISITS = 50;

const REASONS = [
  "NOT_ANSWERING",
  "NOT_FOUND",
  "REFUSED",
  "CLOSED",
  "UNSAFE",
  "PAYMENT_NOT_ANSWERED",
  "LEFT_EARLY",
  "OTHER",
] as const satisfies readonly KeptVisit["reason"][];

/** A later server may have a word that this app was not taught. */
const known = <Word extends string>(words: readonly Word[], said: string | null, other: Word) =>
  words.find((word) => word === said) ?? other;

const momentOf = (text: string | null) => (text === null ? null : Date.parse(text));

const visitOf = (item: VisitItem): KeptVisit => ({
  id: item.id,
  parcelId: item.parcel_id,
  reason: known(REASONS, item.reason, "OTHER"),
  arrivedAtMs: momentOf(item.arrived_at),
  endedAtMs: Date.parse(item.ended_at),
  waitedMs: item.waited_ms,
  calls: item.calls,
  distanceM: item.distance_m,
  pay: known(VISIT_PAYS, item.pay, "LOOK"),
  paidWith: item.paid_with,
  missing: [...new Set((item.missing ?? []).map((one) => known(LACKS, one, "OTHER")))],
  decidedAtMs: momentOf(item.decided_at),
  decidedBecause: item.decided_because,
});

function amount(value: unknown): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0) {
    throw new Error("the server sent no number");
  }
  return value;
}

/** What the server keeps of a rider's own visits. A person has to be signed in to read it. */
export class RiderServer implements VisitsPort {
  constructor(private readonly options: { readonly api: ApiClient; readonly clock: Clock }) {}

  /** The newest ones. Older ones are for support to look up. */
  async list(): Promise<Answer<readonly KeptVisit[]>> {
    return this.ask({ method: "GET", path: `/visits?limit=${MOST_VISITS}` }, (body) =>
      (body as { readonly items: readonly VisitItem[] }).items.map(visitOf),
    );
  }

  async terms(): Promise<Answer<VisitTerms>> {
    return this.ask({ method: "GET", path: "/visit-terms" }, (body) => {
      const said = body as TermsView;
      return {
        waitMs: amount(said.wait_ms),
        calls: amount(said.calls),
        sellerAnswerMs: amount(said.seller_answer_ms),
        nearM: amount(said.near_m),
      };
    });
  }

  /** An older server has no such address, and says so in the words of its router. */
  private async ask<Value>(
    request: ApiRequest,
    read: (body: unknown) => Value,
  ): Promise<Answer<Value>> {
    const result = await this.options.api.send(request);
    if (result.state === "PROBLEM") {
      const { status, message } = result.problem;
      if ((status === 404 && message === "Not Found") || status === 405) return NOT_AVAILABLE;
    }
    const nowMs = this.options.clock.nowMs();
    const answer = answerOf(result, nowMs, (body) => body);
    if (answer.state !== "OK") return answer;
    try {
      return answered(read(answer.value), answer.asOfMs);
    } catch {
      return { state: "FAILED", reference: null };
    }
  }
}
