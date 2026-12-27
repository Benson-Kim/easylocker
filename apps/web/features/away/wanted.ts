/** `AWAY_PAGE=off` takes the worker off every phone that comes back, and leaves nothing behind. */
export function isAwayPageWanted(environment: Record<string, string | undefined>): boolean {
  return environment.AWAY_PAGE !== "off";
}
