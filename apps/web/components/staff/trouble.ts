import type { MutationFailure } from "../../lib/api/useMutation";
import type { MessageKey } from "../../lib/i18n/translate";
import type { correctionsEn } from "../../lib/i18n/corrections.en";
import type { handOnEn } from "../../lib/i18n/handOn.en";
import type { holdersEn } from "../../lib/i18n/holders.en";
import type { objectionEn } from "../../lib/i18n/objection.en";
import type { ourWordEn } from "../../lib/i18n/ourWord.en";
import type { peopleEn } from "../../lib/i18n/people.en";
import type { staffEn } from "../../lib/i18n/staff.en";
import type { withMeEn } from "../../lib/i18n/withMe.en";

type RefusedCode<Key> = Key extends `staff.refused.${infer Code}.title` ? Code : never;
/** Refusals that say what to do next. Any other one shows its reference. */
export type KnownRefusal = RefusedCode<
  | keyof typeof staffEn
  | keyof typeof peopleEn
  | keyof typeof holdersEn
  | keyof typeof correctionsEn
  | keyof typeof withMeEn
  | keyof typeof objectionEn
  | keyof typeof handOnEn
  | keyof typeof ourWordEn
>;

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
  "setting_already_requested",
  "one_is_enough",
  "already_seen",
  "correction_refused",
  "correction_moved",
  "already_corrected",
  "holder_is_right",
  "holder_not_correctable",
  "holder_not_found",
  "return_not_possible",
  "return_already_planned",
  "no_leg_to_give",
  "already_said",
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

/** Refusals that the person can answer inside the same question. */
const ANSWERED_HERE: ReadonlySet<string> = new Set<KnownRefusal>(["too_many_codes"]);

/** Whether asking the same again would only be refused again. */
export function isRefusedForGood(trouble: Trouble | null, now: number): boolean {
  switch (trouble?.kind) {
    case "refused":
      return !ANSWERED_HERE.has(trouble.code);
    case "tooMany":
      return trouble.until === null || trouble.until > now;
    case "noPermission":
    case "signInAgain":
      return true;
    default:
      return false;
  }
}

export const isRefusedAs = (trouble: Trouble | null, code: KnownRefusal): boolean =>
  trouble?.kind === "refused" && trouble.code === code;

export function hasMovedOn(trouble: Trouble | null): boolean {
  return (
    trouble?.kind === "changed" ||
    trouble?.kind === "gone" ||
    (trouble?.kind === "refused" && MOVED_ON.has(trouble.code))
  );
}
