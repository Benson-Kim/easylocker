/** The demo is served in development, and elsewhere only when a deployment asks for it. */
export function isDemoEnabled(environment: Record<string, string | undefined>): boolean {
  return environment.NODE_ENV !== "production" || environment.WEB_DEMO === "on";
}
