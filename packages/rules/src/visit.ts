import { requireFlag, requireInteger, requireMember } from "./checks";

const REASONS = [
  "NOT_FOUND",
  "NOT_ANSWERING",
  "REFUSED",
  "UNSAFE",
  "CLOSED",
  "PAYMENT_NOT_ANSWERED",
  "LEFT_EARLY",
] as const;

export type VisitReason = (typeof REASONS)[number];
export type VisitPart = "DONE" | "NOT_DONE" | "UNCLEAR";
export type VisitMissing = "LEFT_EARLY" | "NO_CLAIM" | "NOT_SAID" | "WAIT" | "CALLS" | "FAR";

/** What a phone measured and what its rider said. A distance nobody could measure is null. */
export interface VisitFacts {
  readonly waitedMs: number;
  readonly calls: number;
  readonly hasNumber: boolean;
  readonly distanceM: number | null;
  readonly accuracyM: number | null;
  /** Asked for a refusal only: whether the recipient stood in front of the rider. */
  readonly met?: boolean;
}

export interface VisitTerms {
  readonly waitMs: number;
  readonly calls: number;
  readonly sellerAnswerMs: number;
  readonly nearM: number;
}

export interface VisitJudgement {
  readonly part: VisitPart;
  readonly missing: readonly VisitMissing[];
}

const known: ReadonlySet<string> = new Set(REASONS);

/**
 * Whether a rider did their part at a door that stayed shut. Whatever is missing is a question for
 * a person, never an answer against the rider. Only a visit that the rider broke off is settled
 * here. Danger asks for nothing.
 */
export function judgeVisit(
  reason: VisitReason,
  facts: VisitFacts | null,
  saidPaid: boolean,
  terms: VisitTerms,
): VisitJudgement {
  requireMember(reason, known);
  requireFlag(saidPaid);
  if (facts !== null) requireFacts(facts);
  for (const value of [terms.waitMs, terms.calls, terms.sellerAnswerMs, terms.nearM]) {
    requireInteger(value);
  }
  if (reason === "UNSAFE") return { part: "DONE", missing: [] };
  if (reason === "LEFT_EARLY") return { part: "NOT_DONE", missing: ["LEFT_EARLY"] };
  const missing: VisitMissing[] = [];
  if (reason === "PAYMENT_NOT_ANSWERED" && !saidPaid) missing.push("NO_CLAIM");
  if (facts !== null) missing.push(...missingFrom(reason, facts, terms));
  else missing.push("NOT_SAID");
  return { part: missing.length > 0 ? "UNCLEAR" : "DONE", missing };
}

function requireFacts(facts: VisitFacts) {
  requireInteger(facts.waitedMs);
  requireInteger(facts.calls);
  requireFlag(facts.hasNumber);
  if (facts.met !== undefined) requireFlag(facts.met);
  for (const value of [facts.distanceM, facts.accuracyM]) {
    if (value !== null) requireInteger(value);
  }
}

function missingFrom(reason: VisitReason, facts: VisitFacts, terms: VisitTerms): VisitMissing[] {
  const missing: VisitMissing[] = [];
  const isNobody = reason === "NOT_ANSWERING";
  const wait = isNobody ? terms.waitMs : terms.sellerAnswerMs;
  if ((isNobody || reason === "PAYMENT_NOT_ANSWERED") && facts.waitedMs < wait) {
    missing.push("WAIT");
  }
  const asksForAll = isNobody || reason === "NOT_FOUND";
  const calls = asksForAll ? terms.calls : Math.min(1, terms.calls);
  const asksForCalls = asksForAll || reason === "CLOSED";
  if (asksForCalls && facts.hasNumber && facts.calls < calls) missing.push("CALLS");
  if (reason === "REFUSED" && facts.met !== true && facts.calls < calls) missing.push("CALLS");
  if (reason !== "NOT_FOUND" && isFar(facts, terms)) missing.push("FAR");
  return missing;
}

/** The phone's own doubt about where it is counts for the rider. */
function isFar(facts: VisitFacts, terms: VisitTerms): boolean {
  if (facts.distanceM === null) return false;
  return facts.distanceM - (facts.accuracyM ?? 0) > terms.nearM;
}
