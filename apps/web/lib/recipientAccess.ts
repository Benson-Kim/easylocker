/** Closed until the server has a way in for people with no account, and a deployment asks for it. */
export function areRecipientPagesOpen(environment: Record<string, string | undefined>): boolean {
  return environment.RECIPIENT_PAGES === "on";
}
