import type { ProblemCode } from "../../lib/api/problem";
import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";

export type TillTrouble = { kind: "notATill" } | { kind: "signInAgain" } | WriteTrouble;

const NOT_A_TILL = new Set<ProblemCode>(["invalid_till", "validation_failed"]);

export function tillTrouble(state: MutationState): TillTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.code === "stale_version") return { kind: "changed" };
  if (problem.code === "proof_needed") return { kind: "signInAgain" };
  if (NOT_A_TILL.has(problem.code)) return { kind: "notATill" };
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}

/** What is said in the question itself. Everything else sends the person back to the page. */
export function isForTheQuestion(trouble: TillTrouble | null): trouble is WriteTrouble {
  return (
    trouble !== null &&
    trouble.kind !== "notATill" &&
    trouble.kind !== "signInAgain" &&
    trouble.kind !== "changed"
  );
}
