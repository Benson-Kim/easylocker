export interface ProxySettings {
  apiBaseUrl: URL;
  /** The address people open. Null in development, where the request's own host is used. */
  webOrigin: string | null;
  /** How many proxies of ours add to X-Forwarded-For before a request gets here. */
  trustedProxies: number;
  readTimeoutMs: number;
  writeTimeoutMs: number;
}

const READ_TIMEOUT_MS = 10_000;
const WRITE_TIMEOUT_MS = 20_000;

export class ProxyMisconfigured extends Error {
  override readonly name = "ProxyMisconfigured";
}

function address(name: string, value: string | undefined): URL {
  const parsed = value && URL.canParse(value) ? new URL(value) : null;
  if (!parsed || !["http:", "https:"].includes(parsed.protocol)) {
    throw new ProxyMisconfigured(`${name} must be an http or https address`);
  }
  return parsed;
}

function count(name: string, value: string | undefined): number {
  const parsed = Number(value ?? 0);
  if (!Number.isInteger(parsed) || parsed < 0) {
    throw new ProxyMisconfigured(`${name} must be a whole number, 0 or more`);
  }
  return parsed;
}

export function proxySettings(environment: Record<string, string | undefined>): ProxySettings {
  const { API_BASE_URL, WEB_ORIGIN, WEB_TRUSTED_PROXIES, NODE_ENV } = environment;
  const needsOrigin = NODE_ENV === "production" || WEB_ORIGIN !== undefined;
  return {
    apiBaseUrl: address("API_BASE_URL", API_BASE_URL),
    webOrigin: needsOrigin ? address("WEB_ORIGIN", WEB_ORIGIN).origin : null,
    trustedProxies: count("WEB_TRUSTED_PROXIES", WEB_TRUSTED_PROXIES),
    readTimeoutMs: READ_TIMEOUT_MS,
    writeTimeoutMs: WRITE_TIMEOUT_MS,
  };
}
