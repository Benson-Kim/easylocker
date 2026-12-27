import { OfflineError } from "../offline/errors";
import type { CodeResult } from "../offline/codeDesk";
import type { Obstacle } from "../screens/handover";

export type AfterCheck =
  | { readonly kind: "ACCEPTED"; readonly atMs: number }
  | { readonly kind: "NOT_MATCHED"; readonly triesLeft: number | null }
  | { readonly kind: "KEEP"; readonly obstacle: Obstacle };

/** What a person sees after a check. A wrong code never says which part was wrong. */
export function afterCheck(result: CodeResult, triesLeft: number | null): AfterCheck {
  switch (result.outcome) {
    case "ACCEPTED":
      return { kind: "ACCEPTED", atMs: result.event.occurred_at_ms };
    case "WRONG_CODE":
      return triesLeft === 0
        ? { kind: "KEEP", obstacle: { kind: "LOCKED" } }
        : { kind: "NOT_MATCHED", triesLeft };
    case "LOCKED":
      return { kind: "KEEP", obstacle: { kind: "LOCKED" } };
    case "EXPIRED":
      return { kind: "KEEP", obstacle: { kind: "EXPIRED" } };
    case "NOT_YET_VALID":
      return { kind: "KEEP", obstacle: { kind: "NOT_YET", fromMs: null } };
    case "ALREADY_USED":
      return { kind: "KEEP", obstacle: { kind: "USED", atMs: null } };
  }
}

/** Nothing here says that the code was not used: the phone may have failed just after storing it. */
export function afterFailure(error: unknown, isOnline: boolean): Obstacle {
  const code = error instanceof OfflineError ? error.code : null;
  switch (code) {
    case "GRANT_NOT_ARMED":
      return { kind: "NO_CHECK", isOnline };
    case "DEVICE_NOT_ACTIVE":
    case "DEVICE_STOPPED":
    case "LOG_DAMAGED":
      return { kind: "NOT_ACTIVE" };
    default:
      return { kind: "NOT_SAVED", isFull: code === "STORAGE_FULL" };
  }
}
