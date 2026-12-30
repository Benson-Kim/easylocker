import { isIP } from "node:net";

import { parseProblem } from "@easylocker/contracts";

import { newReference, type ProxyRefusal, refusal } from "./answers";
import { EXPECTED_ORGANISATION } from "../api/problem";
import { findRoute, hasOnlyKnownQuery, type UpstreamRoute, UUID } from "./routes";
import {
  endedSession,
  isToken,
  keptOrganisation,
  noOrganisation,
  openOrganisation,
  sessionToken,
  startedSession,
} from "./sessionCookie";
import type { ProxySettings } from "./settings";

export interface ProxyLogEntry {
  event: "bff.finished" | "bff.refused";
  requestId: string;
  method: string;
  route: string;
  status: number;
  reason?: ProxyRefusal;
  reference?: string;
}

export interface ProxyTools {
  settings: () => ProxySettings;
  fetch: typeof fetch;
  newRequestId: () => string;
  log: (entry: ProxyLogEntry) => void;
}

const PREFIX = "/api";
const MAX_BODY_BYTES = 64 * 1024;
/** `date` goes with them because the page measures every age by the API's time. */
const REPLY_HEADERS = ["x-request-id", "retry-after", "idempotency-replayed", "date"];

class Refused extends Error {
  constructor(readonly code: ProxyRefusal) {
    super(code);
  }
}

export function createProxy(tools: ProxyTools) {
  return async function answer(request: Request): Promise<Response> {
    const requestId = tools.newRequestId();
    const url = new URL(request.url);
    const path = url.pathname.slice(PREFIX.length);
    const route = findRoute(request.method, path);
    const facts = { requestId, method: request.method, route: route?.path ?? "unmatched" };
    let response: Response;
    try {
      if (!route) throw new Refused("not_forwarded");
      response = await forward({ request, url, path, route, requestId, tools });
      tools.log({ event: "bff.finished", ...facts, status: response.status });
    } catch (error) {
      const code = error instanceof Refused ? error.code : "misconfigured";
      const reference = newReference();
      response = refusal(code, reference);
      const { status } = response;
      // A switch without an answer may have happened.
      if (route && SESSION_VIEWS.has(route.path)) {
        response.headers.append("Set-Cookie", noOrganisation);
      }
      tools.log({ event: "bff.refused", ...facts, status, reason: code, reference });
    }
    response.headers.set("Cache-Control", "no-store");
    response.headers.set("X-Content-Type-Options", "nosniff");
    if (!response.headers.has("X-Request-Id")) response.headers.set("X-Request-Id", requestId);
    return response;
  };
}

interface Call {
  request: Request;
  url: URL;
  path: string;
  route: UpstreamRoute;
  requestId: string;
  tools: ProxyTools;
}

async function forward(call: Call): Promise<Response> {
  const { request, url, path, route, tools } = call;
  const settings = tools.settings();
  requireOwnPage(request, url, settings);
  if (!hasOnlyKnownQuery(route, url.searchParams)) throw new Refused("unknown_parameter");

  const token = sessionToken(request);
  const needsSession = route.session === "uses" || route.session === "ends";
  if (needsSession && !token) throw new Refused("unauthenticated");

  const isWrite = route.method !== "GET";
  const body = isWrite ? await jsonBody(request) : null;
  if (!route.isPersonal && token) await requireShownOrganisation(call, settings, token);
  const target = upstreamUrl(settings, path, url.search);

  const timeout = AbortSignal.timeout(isWrite ? settings.writeTimeoutMs : settings.readTimeoutMs);
  const { status, headers, text } = await ask(tools.fetch, target, {
    method: route.method,
    headers: upstreamHeaders(call, settings, needsSession ? token : null),
    body,
    redirect: "manual",
    cache: "no-store",
    signal: isWrite ? timeout : AbortSignal.any([timeout, request.signal]),
  });

  const reply = new Headers({ "Content-Type": "application/json" });
  for (const name of REPLY_HEADERS) {
    const value = headers.get(name);
    if (value) reply.set(name, value);
  }
  const succeeded = status < 300;
  if (route.session === "starts" && succeeded) {
    const { token: started, expiresAt } = startedBy(text);
    reply.append("Set-Cookie", startedSession(started, expiresAt));
    reply.append("Set-Cookie", noOrganisation);
    return Response.json({ expires_at: expiresAt.toISOString() }, { status, headers: reply });
  }
  const isOver = needsSession && status === 401 && !isWrongSecret(text);
  if (isOver || (route.session === "ends" && succeeded)) {
    reply.append("Set-Cookie", endedSession);
    reply.append("Set-Cookie", noOrganisation);
  } else if (SESSION_VIEWS.has(route.path)) {
    const organisation = succeeded ? activeIn(text) : null;
    reply.append("Set-Cookie", organisation ? keptOrganisation(organisation) : noOrganisation);
  }
  return new Response(text, { status, headers: reply });
}

function upstreamUrl({ apiBaseUrl }: ProxySettings, path: string, search = ""): URL {
  const target = new URL(apiBaseUrl);
  target.pathname = `${target.pathname.replace(/\/$/, "")}${path}`;
  target.search = search;
  return target;
}

const SESSION_VIEWS = new Set(["/session", "/session/organisation"]);

function activeIn(text: string): string | null {
  try {
    const { active_organisation_id: id } = JSON.parse(text) as { active_organisation_id?: unknown };
    return typeof id === "string" && UUID.test(id) ? id : null;
  } catch {
    return null;
  }
}

/**
 * Tabs share one session, and only one organisation is open in it. A page that shows another one
 * gets nothing read and nothing written. The API checks writes again; it does not check reads.
 */
async function requireShownOrganisation(
  { request, tools, requestId }: Call,
  settings: ProxySettings,
  token: string,
): Promise<void> {
  const shown = request.headers.get(EXPECTED_ORGANISATION);
  if (shown === null) return;
  let open = openOrganisation(request);
  if (open === null) {
    const { status, text } = await ask(tools.fetch, upstreamUrl(settings, "/session"), {
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${token}`,
        "X-Request-Id": requestId,
      },
      redirect: "manual",
      cache: "no-store",
      signal: AbortSignal.any([AbortSignal.timeout(settings.readTimeoutMs), request.signal]),
    });
    if (status >= 300) return;
    open = activeIn(text);
  }
  if (open?.toLowerCase() !== shown.toLowerCase()) throw new Refused("organisation_changed");
}

/** SameSite keeps most foreign requests out. This also stops a sibling subdomain and login CSRF. */
function requireOwnPage(request: Request, url: URL, { webOrigin }: ProxySettings): void {
  const site = request.headers.get("sec-fetch-site");
  if (site && site !== "same-origin" && site !== "none") throw new Refused("foreign_origin");
  if (request.method === "GET") return;
  const own = webOrigin ?? `${url.protocol}//${request.headers.get("host") ?? url.host}`;
  if (request.headers.get("origin") !== own) throw new Refused("foreign_origin");
}

async function jsonBody(request: Request): Promise<string | null> {
  if (Number(request.headers.get("content-length") ?? 0) > MAX_BODY_BYTES) {
    throw new Refused("request_too_large");
  }
  const reader = request.body?.getReader();
  if (!reader) return null;
  const decoder = new TextDecoder();
  let received = 0;
  let text = "";
  for (let part = await reader.read(); !part.done; part = await reader.read()) {
    received += part.value.byteLength;
    if (received > MAX_BODY_BYTES) {
      await reader.cancel();
      throw new Refused("request_too_large");
    }
    text += decoder.decode(part.value, { stream: true });
  }
  text += decoder.decode();
  if (text === "") return null;
  const type = request.headers.get("content-type") ?? "";
  if (type.split(";")[0]?.trim().toLowerCase() !== "application/json")
    throw new Refused("not_json");
  return text;
}

function upstreamHeaders(
  { request, requestId }: Call,
  settings: ProxySettings,
  token: string | null,
): Headers {
  const headers = new Headers({ Accept: "application/json", "X-Request-Id": requestId });
  if (request.method !== "GET") headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const key = request.headers.get("idempotency-key");
  if (key) headers.set("Idempotency-Key", key);
  const shown = request.headers.get(EXPECTED_ORGANISATION);
  if (shown && UUID.test(shown)) headers.set(EXPECTED_ORGANISATION, shown);
  const client = clientAddress(request, settings.trustedProxies);
  if (client) headers.set("X-Forwarded-For", client);
  return headers;
}

/** Each proxy adds the address it saw at the end, so only the last entries can be believed. */
function clientAddress(request: Request, trustedProxies: number): string | null {
  if (trustedProxies === 0) return null;
  const chain = (request.headers.get("x-forwarded-for") ?? "").split(",");
  const address = chain.at(-trustedProxies)?.trim() ?? "";
  return isIP(address) ? address : null;
}

interface UpstreamAnswer {
  status: number;
  headers: Headers;
  text: string;
}

function failureOf(error: unknown): ProxyRefusal {
  const name = error instanceof Error ? error.name : "";
  if (name === "TimeoutError") return "upstream_timeout";
  return name === "AbortError" ? "page_left" : "upstream_unreachable";
}

async function ask(send: typeof fetch, target: URL, init: RequestInit): Promise<UpstreamAnswer> {
  let answer: UpstreamAnswer;
  try {
    const response = await send(target, init);
    answer = { status: response.status, headers: response.headers, text: await response.text() };
  } catch (error) {
    throw new Refused(failureOf(error));
  }
  const isJson = (answer.headers.get("content-type") ?? "").includes("application/json");
  const isRedirect = answer.status >= 300 && answer.status < 400;
  if (!isJson || isRedirect || answer.status < 200) throw new Refused("upstream_unexpected");
  return answer;
}

/** A wrong current password is refused with 401 as well, and the person is still signed in. */
function isWrongSecret(text: string): boolean {
  return parseProblem({ status: 401, bodyText: text }).code === "sign_in_failed";
}

function startedBy(text: string): { token: string; expiresAt: Date } {
  try {
    const { token, expires_at } = JSON.parse(text) as { token?: unknown; expires_at?: unknown };
    const expiresAt = new Date(String(expires_at));
    if (isToken(token) && !Number.isNaN(expiresAt.getTime())) return { token, expiresAt };
  } catch {
    throw new Refused("upstream_unexpected");
  }
  throw new Refused("upstream_unexpected");
}
