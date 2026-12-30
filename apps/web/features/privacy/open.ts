export const PRIVACY_PATH = "/privacy";

/**
 * Closed until a deployment asks for it. The page calls itself a draft whatever is asked: only a
 * change to the page itself, once its words are approved, takes that away.
 */
export function privacyHref(environment: Record<string, string | undefined>): string | null {
  return environment.PRIVACY_NOTICE === "draft" ? PRIVACY_PATH : null;
}
