/** The prefix makes browsers refuse the cookie unless it is Secure, host-only and for every path. */
export const SESSION_COOKIE = "__Host-session";

const TOKEN = /^[\w.~+/=-]{16,512}$/;
/** Lax, not Strict, so that a link from a message still opens a page signed in. */
const ATTRIBUTES = "Path=/; HttpOnly; Secure; SameSite=Lax";

export function isToken(value: unknown): value is string {
  return typeof value === "string" && TOKEN.test(value);
}

export function sessionToken(request: Request): string | null {
  for (const pair of (request.headers.get("cookie") ?? "").split(";")) {
    const [name = "", ...value] = pair.trim().split("=");
    if (name === SESSION_COOKIE) {
      const token = value.join("=");
      return isToken(token) ? token : null;
    }
  }
  return null;
}

export function startedSession(token: string, expiresAt: Date): string {
  return `${SESSION_COOKIE}=${token}; ${ATTRIBUTES}; Expires=${expiresAt.toUTCString()}`;
}

export const endedSession = `${SESSION_COOKIE}=; ${ATTRIBUTES}; Max-Age=0`;
