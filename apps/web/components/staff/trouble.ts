import type { MutationFailure } from "../../lib/api/useMutation";
import type { MessageKey } from "../../lib/i18n/translate";
import type { staffEn } from "../../lib/i18n/staff.en";

type RefusedCode<Key> = Key extends `staff.refused.${infer Code}.title` ? Code : never;
/** Refusals that say what to do next. Any other one shows its reference. */
export type KnownRefusal = RefusedCode<keyof typeof staffEn>;

export type Trouble =
  | { kind: "unknown" }
  | { kind: "changed" }
  | { kind: "gone" }
  | { kind: "noPermission" }
  | { kind: "signInAgain" }
  | { kind: "tooMany"; until: number | null }
  | { kind: "refused"; code: KnownRefusal; message: string }
  | { kind: "broken"; reference: string | null };

const NEEDS_PROOF = new Set(["proof_needed", "sign_in_again"]);
const NO_RIGHT = new Set(["missing_permission", "forbidden"]);

/** After these the copy on screen is out of date, so the question is closed and asked anew. */
const MOVED_ON: ReadonlySet<string> = new Set<KnownRefusal>([
  "request_closed",
  "approval_expired",
  "exception_resolved",
  "exception_status",
  "holder_moved_on",
  "gap_changed",
  "no_gap",
  "device_status",
  "device_revoked",
  "location_status",
  "not_possible_in_this_state",
]);

export function troubleOf(
  { problem, isRefusal }: MutationFailure,
  isKnown: (key: string) => key is MessageKey,
): Trouble {
  if (!isRefusal) return { kind: "unknown" };
  const { code, status, reference, retryAt } = problem;
  if (code === "stale_version") return { kind: "changed" };
  if (NEEDS_PROOF.has(code)) return { kind: "signInAgain" };
  if (isKnown(`staff.refused.${code}.title`))
    return { kind: "refused", code: code as KnownRefusal, message: problem.message };
  if (NO_RIGHT.has(code) || status === 403) return { kind: "noPermission" };
  if (status === 404) return { kind: "gone" };
  if (status === 429) return { kind: "tooMany", until: retryAt };
  return { kind: "broken", reference };
}

export function hasMovedOn(trouble: Trouble | null): boolean {
  return (
    trouble?.kind === "changed" ||
    trouble?.kind === "gone" ||
    (trouble?.kind === "refused" && MOVED_ON.has(trouble.code))
  );
}
