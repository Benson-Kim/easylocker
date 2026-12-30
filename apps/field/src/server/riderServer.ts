import type { Answers, VisitItem } from "@easylocker/contracts";

import type { Clock } from "../offline/ports";
import { type Answer, answered, NOT_AVAILABLE } from "../work/answer";
import type { KeptVisit, Lack, VisitsPort, VisitTerms } from "../work/ports";
import { meaningOf } from "../work/words";
import { type Address, type ApiClient, type ApiRequest, isNoSuchAddress } from "./apiClient";
import { answerOf } from "./places";

export const MOST_VISITS = 50;

const REASONS: Readonly<Record<VisitItem["reason"], KeptVisit["reason"]>> = {
  NOT_ANSWERING: "NOT_ANSWERING",
  NOT_FOUND: "NOT_FOUND",
  REFUSED: "REFUSED",
  CLOSED: "CLOSED",
  UNSAFE: "UNSAFE",
  PAYMENT_NOT_ANSWERED: "PAYMENT_NOT_ANSWERED",
  LEFT_EARLY: "LEFT_EARLY",
};

const PAYS: Readonly<Record<NonNullable<VisitItem["pay"]>, KeptVisit["pay"]>> = {
  DUE: "DUE",
  LOOK: "LOOK",
  NOT_DUE: "NOT_DUE",
  WITH_STOP: "WITH_STOP",
  WITH_ANOTHER: "WITH_ANOTHER",
};

const LACKS: Readonly<Record<NonNullable<VisitItem["missing"]>[number], Lack>> = {
  LEFT_EARLY: "LEFT_EARLY",
  NO_CLAIM: "NO_CLAIM",
  NOT_SAID: "NOT_SAID",
  WAIT: "WAIT",
  CALLS: "CALLS",
  FAR: "FAR",
  HANDED_ON: "HANDED_ON",
  ONE_STOP: "ONE_STOP",
};

const momentOf = (text: string | null) => (text === null ? null : Date.parse(text));

const visitOf = (item: VisitItem): KeptVisit => ({
  id: item.id,
  parcelId: item.parcel_id,
  reason: meaningOf(REASONS, item.reason, "OTHER"),
  arrivedAtMs: momentOf(item.arrived_at),
  endedAtMs: Date.parse(item.ended_at),
  waitedMs: item.waited_ms,
  calls: item.calls,
  distanceM: item.distance_m,
  pay: meaningOf(PAYS, item.pay, "LOOK"),
  paidWith: item.paid_with,
  missing: [...new Set((item.missing ?? []).map((one) => meaningOf(LACKS, one, "OTHER")))],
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
    return this.ask({ address: "GET /visits", query: { limit: MOST_VISITS } }, ({ items }) =>
      items.map(visitOf),
    );
  }

  async terms(): Promise<Answer<VisitTerms>> {
    return this.ask({ address: "GET /visit-terms" }, (said) => ({
      waitMs: amount(said.wait_ms),
      calls: amount(said.calls),
      sellerAnswerMs: amount(said.seller_answer_ms),
      nearM: amount(said.near_m),
    }));
  }

  private async ask<At extends Address, Value>(
    request: ApiRequest<At>,
    read: (body: Answers[At]) => Value,
  ): Promise<Answer<Value>> {
    const result = await this.options.api.send(request);
    if (result.state === "PROBLEM" && isNoSuchAddress(result.problem)) return NOT_AVAILABLE;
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
