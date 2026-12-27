/** The prefix makes browsers refuse the cookie unless it is Secure, host-only and for every path. */
export const SESSION_COOKIE = "__Host-session";
/** Only a note for this proxy about where the session is. The API decides what the person may do. */
export const ORGANISATION_COOKIE = "__Host-organisation";

const TOKEN = /^[\w.~+/=-]{16,512}$/;
/** Lax, not Strict, so that a link from a message still opens a page signed in. */
const ATTRIBUTES = "Path=/; HttpOnly; Secure; SameSite=Lax";

export function isToken(value: unknown): value is string {
  return typeof value === "string" && TOKEN.test(value);
}

function cookie(request: Request, wanted: string): string | null {
  for (const pair of (request.headers.get("cookie") ?? "").split(";")) {
    const [name = "", ...value] = pair.trim().split("=");
    if (name === wanted) return value.join("=");
  }
  return null;
}

export function sessionToken(request: Request): string | null {
  const token = cookie(request, SESSION_COOKIE);
  return isToken(token) ? token : null;
}

/** The organisation the session was last seen in. Null when nobody knows. */
export function openOrganisation(request: Request): string | null {
  return cookie(request, ORGANISATION_COOKIE) || null;
}

export function keptOrganisation(id: string): string {
  return `${ORGANISATION_COOKIE}=${id}; ${ATTRIBUTES}`;
}

export function startedSession(token: string, expiresAt: Date): string {
  return `${SESSION_COOKIE}=${token}; ${ATTRIBUTES}; Expires=${expiresAt.toUTCString()}`;
}

export const noOrganisation = `${ORGANISATION_COOKIE}=; ${ATTRIBUTES}; Max-Age=0`;
export const endedSession = `${SESSION_COOKIE}=; ${ATTRIBUTES}; Max-Age=0`;
