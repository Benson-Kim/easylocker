import { describe, expect, test, vi } from "vitest";

import { formatReference } from "../format/reference";
import { createProxy, type ProxyLogEntry } from "./proxy";
import { proxySettings } from "./settings";

const ORIGIN = "https://portal.example";
const TOKEN = "t0ken-t0ken-t0ken-t0ken";
const ID = "0b0f5b0e-6f5e-4c57-9d43-0d5f6f6f0a11";
const settings = proxySettings({
  API_BASE_URL: "http://api.internal:8000",
  WEB_ORIGIN: ORIGIN,
  WEB_TRUSTED_PROXIES: "1",
});

type Send = (input: URL, init: RequestInit) => Promise<Response>;

function open(send: Send = async () => Response.json({ fine: true }), changes = {}) {
  const upstream = vi.fn(send);
  const entries: ProxyLogEntry[] = [];
  const answer = createProxy({
    settings: () => ({ ...settings, ...changes }),
    fetch: upstream as unknown as typeof fetch,
    newRequestId: () => "request-id-1",
    log: (entry) => entries.push(entry),
  });
  return { answer, upstream, entries };
}

function request(
  method: string,
  path: string,
  headers: Record<string, string> = {},
  body?: string,
) {
  return new Request(`${ORIGIN}/api${path}`, {
    method,
    headers: { cookie: `language=en; __Host-session=${TOKEN}`, ...headers },
    ...(body === undefined ? {} : { body }),
  });
}

const write = (path: string, body: object = {}, headers: Record<string, string> = {}) =>
  request(
    "POST",
    path,
    { origin: ORIGIN, "content-type": "application/json", ...headers },
    JSON.stringify(body),
  );

const codeOf = async (response: Response) =>
  ((await response.clone().json()) as { error: { code: string } }).error.code;

describe("session cookie", () => {
  const signedIn: Send = async () =>
    Response.json({ sign_in_id: ID, token: TOKEN, expires_at: "2027-01-01T00:00:00Z" });

  test("signing in puts the token in a cookie script cannot read, and nowhere else", async () => {
    const { answer, entries } = open(signedIn);
    const response = await answer(write("/sign-in/password", { email: "a", password: "b" }));
    const [cookie] = response.headers.getSetCookie();
    expect(cookie).toBe(
      `__Host-session=${TOKEN}; Path=/; HttpOnly; Secure; SameSite=Lax; Expires=Fri, 01 Jan 2027 00:00:00 GMT`,
    );
    expect(await response.text()).toBe('{"expires_at":"2027-01-01T00:00:00.000Z"}');
    expect(JSON.stringify(entries)).not.toContain(TOKEN);
  });

  test("an old cookie is not sent with a new sign-in", async () => {
    const { answer, upstream } = open(signedIn);
    await answer(write("/sign-in/code", { phone: "1", code: "2" }));
    expect(new Headers(upstream.mock.calls[0]?.[1].headers).get("authorization")).toBeNull();
  });

  test("a sign-in answer without a usable token is an error, never passed on", async () => {
    const { answer } = open(async () => Response.json({ token: "a b; Domain=x", expires_at: "x" }));
    const response = await answer(write("/sign-in/password"));
    expect(response.status).toBe(502);
    expect(await response.text()).not.toContain("Domain");
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  test("the token goes upstream as a bearer token", async () => {
    const { answer, upstream } = open();
    await answer(request("GET", "/session"));
    const headers = new Headers(upstream.mock.calls[0]?.[1].headers);
    expect(headers.get("authorization")).toBe(`Bearer ${TOKEN}`);
    expect(headers.get("cookie")).toBeNull();
  });

  test("without a session nothing is asked upstream", async () => {
    const { answer, upstream } = open();
    const response = await answer(request("GET", "/parcels", { cookie: "language=en" }));
    expect(response.status).toBe(401);
    expect(await codeOf(response)).toBe("unauthenticated");
    expect(upstream).not.toHaveBeenCalled();
  });

  test("signing out and an ended session both remove the cookie; a failed sign-out keeps it", async () => {
    const ended = await open().answer(write("/session/sign-out"));
    expect(ended.headers.get("set-cookie")).toMatch(/^__Host-session=; .*HttpOnly.*Max-Age=0$/);
    const over = open(async () => Response.json({}, { status: 401 }));
    const expired = await over.answer(request("GET", "/session"));
    expect(expired.headers.get("set-cookie")).toContain("Max-Age=0");
    const down = open(async () => Response.json({}, { status: 503 }));
    const failed = await down.answer(write("/session/sign-out"));
    expect(failed.headers.get("set-cookie")).toBeNull();
  });
});

describe("signing out everywhere and changing the password", () => {
  const change = () =>
    request(
      "PUT",
      "/account/password-sign-in",
      { origin: ORIGIN, "content-type": "application/json" },
      JSON.stringify({
        email: "a@b.example",
        current_password: "old one",
        new_password: "new one",
      }),
    );

  test("both end the session of this browser too", async () => {
    for (const sent of [write("/session/sign-out-everywhere"), change()]) {
      const response = await open().answer(sent);
      expect(response.headers.get("set-cookie")).toMatch(/^__Host-session=; .*Max-Age=0$/);
    }
  });

  test("a wrong current password leaves the person signed in", async () => {
    const error = { code: "sign_in_failed", message: "No.", reference: "E7K4MQ29", fields: [] };
    const { answer } = open(async () => Response.json({ error }, { status: 401 }));
    const response = await answer(change());
    expect(response.status).toBe(401);
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  test("a session that is over is still taken away", async () => {
    const error = { code: "not_signed_in", message: "No.", reference: "E7K4MQ29", fields: [] };
    const { answer } = open(async () => Response.json({ error }, { status: 401 }));
    expect((await answer(change())).headers.get("set-cookie")).toContain("Max-Age=0");
  });

  test("no password reaches the log", async () => {
    const { answer, entries } = open();
    await answer(change());
    expect(JSON.stringify(entries)).not.toMatch(/old one|new one|a@b/);
  });
});

describe("origin", () => {
  test.each([
    ["another site", { origin: "https://evil.example" }],
    ["a look-alike", { origin: `${ORIGIN}.evil.example` }],
    ["a sibling subdomain", { origin: "https://other.portal.example" }],
    ["plain http", { origin: "http://portal.example" }],
    ["an opaque origin", { origin: "null" }],
    ["a cross-site fetch", { "sec-fetch-site": "cross-site" }],
    ["a same-site fetch", { "sec-fetch-site": "same-site" }],
  ])("a write from %s is refused", async (_, headers) => {
    const { answer, upstream } = open();
    const response = await answer(write("/parcels", {}, headers));
    expect(response.status).toBe(403);
    expect(await codeOf(response)).toBe("foreign_origin");
    expect(upstream).not.toHaveBeenCalled();
  });

  test("a write without an origin is refused, signing in included", async () => {
    for (const path of ["/parcels", "/sign-in/password", "/session/sign-out"]) {
      const { answer, upstream } = open();
      const sent = request("POST", path, { "content-type": "application/json" }, "{}");
      expect((await answer(sent)).status).toBe(403);
      expect(upstream).not.toHaveBeenCalled();
    }
  });

  test("a form or plain text body is refused even from our own origin", async () => {
    for (const type of ["text/plain", "application/x-www-form-urlencoded"]) {
      const { answer, upstream } = open();
      expect((await answer(write("/parcels", {}, { "content-type": type }))).status).toBe(415);
      expect(upstream).not.toHaveBeenCalled();
    }
  });

  test("no answer lets another origin read it", async () => {
    const { answer } = open();
    const response = await answer(request("GET", "/session", { origin: "https://evil.example" }));
    expect(
      [...response.headers.keys()].filter((name) => name.startsWith("access-control")),
    ).toEqual([]);
  });
});

describe("allow-list", () => {
  test.each([
    ["GET", "/organisations/x"],
    ["GET", "/rate-cards"],
    ["GET", "/health/ready"],
    ["GET", "/parcels/not-an-id"],
    ["GET", `/parcels/${ID}/`],
    ["GET", `/parcels/${ID}/cancel`],
    ["GET", "/parcels/..%2Frate-cards"],
    ["GET", "/parcels/../rate-cards"],
    ["GET", "//evil.example/parcels"],
    ["GET", "/http://evil.example/"],
    ["POST", "/session"],
    ["PATCH", `/parcels/${ID}`],
    ["GET", `/pay-on-delivery/${ID}`],
    ["POST", "/pay-on-delivery/till/confirm"],
    ["GET", `/pay-on-delivery/${ID}/confirm`],
  ])("%s %s is not forwarded", async (method, path) => {
    const { answer, upstream } = open();
    const headers = { origin: ORIGIN, "content-type": "application/json" };
    const response = await answer(
      request(method, path, headers, method === "GET" ? undefined : "{}"),
    );
    expect(response.status).toBe(404);
    expect(upstream).not.toHaveBeenCalled();
  });

  test.each([
    ["GET", "/pay-on-delivery?status=CLAIMED_PAID&limit=25&cursor=a"],
    ["GET", "/pay-on-delivery/till"],
    ["PUT", "/pay-on-delivery/till"],
    ["POST", `/pay-on-delivery/${ID}/confirm`],
    ["POST", `/pay-on-delivery/${ID}/dispute`],
    ["POST", `/pay-on-delivery/${ID}/waive`],
    ["PATCH", `/organisations/${ID}`],
    ["GET", `/organisations/${ID}/members?limit=100&cursor=a`],
    ["POST", `/organisations/${ID}/members`],
    ["PUT", `/organisations/${ID}/members/${ID}/role`],
    ["POST", `/organisations/${ID}/members/${ID}/remove`],
    ["POST", `/invitations/${ID}/accept`],
    ["POST", `/invitations/${ID}/decline`],
    ["POST", "/session/sign-out-everywhere"],
    ["PUT", "/account/password-sign-in"],
  ])("%s %s goes on with the session, and only with one", async (method, path) => {
    const headers = { origin: ORIGIN, "content-type": "application/json" };
    const body = method === "GET" ? undefined : "{}";
    const { answer, upstream } = open();
    const signedOut = request(method, path, { ...headers, cookie: "language=en" }, body);
    expect((await answer(signedOut)).status).toBe(401);
    expect(upstream).not.toHaveBeenCalled();
    await answer(request(method, path, headers, body));
    expect(String(upstream.mock.calls[0]?.[0])).toBe(`http://api.internal:8000${path}`);
  });

  test("a till is never written to the log", async () => {
    const { answer, upstream, entries } = open();
    const headers = { origin: ORIGIN, "content-type": "application/json" };
    const body = JSON.stringify({ version: 0, till: "111111" });
    await answer(request("PUT", "/pay-on-delivery/till", headers, body));
    expect(upstream.mock.calls[0]?.[1].body).toBe(body);
    expect(entries).toHaveLength(1);
    expect(JSON.stringify(entries)).not.toContain("111111");
  });

  test("only query names the route knows go on", async () => {
    const { answer, upstream } = open();
    expect((await answer(request("GET", "/parcels?seller=other"))).status).toBe(400);
    await answer(request("GET", "/parcels?status=BOOKED&status=READY&search=a%26limit%3D9"));
    expect(upstream).toHaveBeenCalledTimes(1);
    expect(String(upstream.mock.calls[0]?.[0])).toBe(
      "http://api.internal:8000/parcels?status=BOOKED&status=READY&search=a%26limit%3D9",
    );
  });
});

describe("forwarding", () => {
  test("one organisation and one recipient can be read, and neither can be deleted", async () => {
    const { answer, upstream } = open();
    for (const path of [`/organisations/${ID}`, `/recipients/${ID}`]) {
      expect((await answer(request("GET", path))).status, path).toBe(200);
      const gone = await answer(request("DELETE", path, { origin: ORIGIN }));
      expect(await codeOf(gone), path).toBe("not_forwarded");
    }
    expect(upstream).toHaveBeenCalledTimes(2);
  });

  test("registering needs a session and passes the tax number on without logging it", async () => {
    const { answer, upstream, entries } = open();
    const body = { name: "Njeri", tax_id: { kind: "KRA_PIN", value: "P000000000X" } };
    const signedOut = await answer(write("/organisations", body, { cookie: "language=en" }));
    expect(signedOut.status).toBe(401);
    expect(upstream).not.toHaveBeenCalled();
    expect((await answer(write("/organisations", body))).status).toBe(200);
    expect(upstream.mock.calls[0]?.[1].body).toBe(JSON.stringify(body));
    expect(JSON.stringify(entries)).not.toContain("P000000000X");
  });

  test("carries the request id, the idempotency key and the believable client address", async () => {
    const { answer, upstream } = open();
    await answer(
      write(
        "/parcels",
        { a: 1 },
        {
          "idempotency-key": "k".repeat(20),
          "x-forwarded-for": "6.6.6.6, 41.90.1.2",
          "x-request-id": "chosen-by-browser",
          authorization: "Bearer chosen-by-browser",
        },
      ),
    );
    const init = upstream.mock.calls[0]?.[1];
    const headers = new Headers(init?.headers);
    expect(headers.get("x-request-id")).toBe("request-id-1");
    expect(headers.get("idempotency-key")).toBe("k".repeat(20));
    expect(headers.get("x-forwarded-for")).toBe("41.90.1.2");
    expect(headers.get("authorization")).toBe(`Bearer ${TOKEN}`);
    expect(init?.body).toBe('{"a":1}');
    expect(init?.redirect).toBe("manual");
  });

  test("with no trusted proxy, a client address in a header is not believed", async () => {
    const { answer, upstream } = open(undefined, { trustedProxies: 0 });
    await answer(request("GET", "/session", { "x-forwarded-for": "6.6.6.6" }));
    expect(new Headers(upstream.mock.calls[0]?.[1].headers).get("x-forwarded-for")).toBeNull();
  });

  test("an error of the API passes through with its status, body and reference", async () => {
    const body = { error: { code: "price_changed", message: "m", reference: "E9TR 4K7M" } };
    const { answer } = open(async () =>
      Response.json(body, {
        status: 409,
        headers: {
          "x-request-id": "api-id",
          "retry-after": "30",
          date: "Thu, 24 Dec 2026 11:12:00 GMT",
          server: "secret",
        },
      }),
    );
    const response = await answer(write("/parcels"));
    expect(response.status).toBe(409);
    expect(await response.json()).toEqual(body);
    expect(response.headers.get("x-request-id")).toBe("api-id");
    expect(response.headers.get("retry-after")).toBe("30");
    expect(response.headers.get("date")).toBe("Thu, 24 Dec 2026 11:12:00 GMT");
    expect(response.headers.get("server")).toBeNull();
    expect(response.headers.get("cache-control")).toBe("no-store");
  });

  test("a slow API ends in a timeout with a reference", async () => {
    const never: Send = (_, init) =>
      new Promise((_resolve, reject) => {
        init.signal?.addEventListener("abort", () => reject(init.signal?.reason));
      });
    const { answer, entries } = open(never, { readTimeoutMs: 20, writeTimeoutMs: 20 });
    for (const sent of [request("GET", "/session"), write("/parcels")]) {
      const response = await answer(sent);
      expect(response.status).toBe(504);
      const { error } = (await response.json()) as { error: { code: string; reference: string } };
      expect(error.code).toBe("upstream_timeout");
      expect(formatReference(error.reference)).toHaveLength(9);
      expect(entries.at(-1)?.reference).toBe(error.reference);
    }
  });

  test("a page that stops waiting is not logged as an outage", async () => {
    const page = new AbortController();
    const never: Send = (_, init) =>
      new Promise((_resolve, reject) => {
        init.signal?.addEventListener("abort", () => reject(init.signal?.reason));
        page.abort();
      });
    const { answer, entries } = open(never);
    await answer(new Request(request("GET", "/session"), { signal: page.signal }));
    expect(entries.at(-1)).toMatchObject({ status: 499, reason: "page_left" });
  });

  test.each<[string, Send, string]>([
    ["is down", () => Promise.reject(new TypeError("fetch failed")), "upstream_unreachable"],
    [
      "redirects",
      async () => new Response(null, { status: 302, headers: { location: "http://x" } }),
      "upstream_unexpected",
    ],
    [
      "answers with a page",
      async () => new Response("<script>", { headers: { "content-type": "text/html" } }),
      "upstream_unexpected",
    ],
  ])("when the API %s the person gets our own error", async (_, send, code) => {
    const response = await open(send).answer(request("GET", "/session"));
    expect(response.status).toBe(502);
    expect(await codeOf(response)).toBe(code);
  });

  test("a body over the limit is refused, whatever length it claims", async () => {
    const { answer, upstream } = open();
    expect((await answer(write("/parcels", { a: "x".repeat(70_000) }))).status).toBe(413);
    expect(upstream).not.toHaveBeenCalled();
  });
});

describe("settings", () => {
  test("production does not start guessing its own address", () => {
    const API_BASE_URL = "http://api.internal";
    expect(() => proxySettings({ NODE_ENV: "production", API_BASE_URL })).toThrow("WEB_ORIGIN");
    expect(() => proxySettings({})).toThrow("API_BASE_URL");
    expect(() => proxySettings({ API_BASE_URL: "file:///etc/passwd" })).toThrow("API_BASE_URL");
    expect(() => proxySettings({ API_BASE_URL, WEB_TRUSTED_PROXIES: "-1" })).toThrow("WEB_TRUSTED");
    expect(proxySettings({ API_BASE_URL }).webOrigin).toBeNull();
  });

  test("a missing setting is an error with a reference, not a crash", async () => {
    const answer = createProxy({
      settings: () => proxySettings({}),
      fetch,
      newRequestId: () => "id",
      log: () => undefined,
    });
    const response = await answer(request("GET", "/session"));
    expect(response.status).toBe(500);
    expect(await codeOf(response)).toBe("misconfigured");
  });
});

describe("the organisation a page shows", () => {
  const A = "11111111-1111-4111-8111-111111111111";
  const B = "22222222-2222-4222-8222-222222222222";
  const session = (id: string | null) => Response.json({ active_organisation_id: id });
  const asking = (shown: string, open: string | null, path = "/parcels") =>
    request("GET", path, {
      cookie: `__Host-session=${TOKEN}${open ? `; __Host-organisation=${open}` : ""}`,
      "x-expected-organisation": shown,
    });

  test("goes upstream when it is an id, and only then", async () => {
    const { answer, upstream } = open();
    const cookie = `__Host-session=${TOKEN}; __Host-organisation=${A}`;
    await answer(write("/recipients", {}, { cookie, "x-expected-organisation": A }));
    const sent = new Headers(upstream.mock.calls[0]?.[1].headers);
    expect(sent.get("x-expected-organisation")).toBe(A);
  });

  test.each(["GET", "POST"])("%s for another one than is open is not forwarded", async (method) => {
    const { answer, upstream } = open();
    const cookie = `__Host-session=${TOKEN}; __Host-organisation=${B}`;
    const headers = { cookie, "x-expected-organisation": A };
    const response = await answer(
      method === "GET" ? request("GET", "/recipients", headers) : write("/recipients", {}, headers),
    );
    expect([response.status, await codeOf(response)]).toEqual([409, "organisation_changed"]);
    expect(upstream).not.toHaveBeenCalled();
  });

  test.each([
    [A, 200],
    [B, 409],
    [null, 409],
  ])("when nobody knows which is open the session is asked: %s gives %i", async (id, status) => {
    const { answer, upstream } = open(async (url) =>
      url.pathname === "/session" ? session(id) : Response.json({ items: [] }),
    );
    expect((await answer(asking(A, null))).status).toBe(status);
    expect(upstream.mock.calls.map(([url]) => url.pathname)[0]).toBe("/session");
  });

  test("the way back and the person's own account are never refused", async () => {
    const { answer } = open(async () => session(A));
    const headers = {
      cookie: `__Host-session=${TOKEN}; __Host-organisation=${B}`,
      "x-expected-organisation": A,
    };
    for (const path of ["/session/sign-out", `/invitations/${ID}/accept`, "/organisations"]) {
      expect((await answer(write(path, {}, headers))).status).toBe(200);
    }
    expect((await answer(asking(A, B, "/session"))).status).toBe(200);
  });

  test("is noted from the session, and forgotten when a switch got no answer", async () => {
    const known = await open(async () => session(B)).answer(request("GET", "/session"));
    expect(known.headers.getSetCookie()).toEqual([
      `__Host-organisation=${B}; Path=/; HttpOnly; Secure; SameSite=Lax`,
    ]);
    const lost = open(async () => {
      throw new TypeError("no answer");
    });
    const response = await lost.answer(
      new Request(`${ORIGIN}/api/session/organisation`, {
        method: "PUT",
        headers: {
          cookie: `__Host-session=${TOKEN}; __Host-organisation=${A}`,
          origin: ORIGIN,
          "content-type": "application/json",
        },
        body: "{}",
      }),
    );
    expect(response.headers.getSetCookie()).toEqual([
      "__Host-organisation=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0",
    ]);
  });
});
