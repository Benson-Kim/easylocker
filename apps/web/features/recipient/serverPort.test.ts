import { describe, expect, test, vi } from "vitest";

import { proxySettings } from "../../lib/bff/settings";
import { addressOf, linkTokenIn, pageAt } from "./address";
import { respond } from "./respond";
import { PARCEL_COOKIE, serverPort } from "./serverPort";
import type { PageId } from "./view";

const NOW = Date.parse("2025-12-31T14:06:00+03:00");
const NUMBER = "4821709344156";
const TOKEN = "t".repeat(43);
const LINK = "l".repeat(43);
const settings = proxySettings({
  API_BASE_URL: "http://api.internal:8000",
  WEB_ORIGIN: "https://example.test",
  WEB_TRUSTED_PROXIES: "1",
});
const matched = { result: "matched", standing: "owner", tries_left: null, visit_token: TOKEN };
const refused = (status: number, code: string, headers = {}) =>
  Response.json(
    { error: { code, message: code, reference: "E7K4MQ29", fields: [] } },
    { status, headers },
  );

type Server = Record<string, () => Response>;

async function visit(
  page: PageId,
  server: Server,
  { fields, cookie = "" }: { fields?: Record<string, string>; cookie?: string } = {},
) {
  const send = vi.fn<typeof fetch>(async (input, init) => {
    const { pathname } = new URL(String(input));
    const answer = server[`${init?.method} ${pathname}`];
    if (!answer) throw new Error(`nobody answers ${init?.method} ${pathname}`);
    return answer();
  });
  const body = fields ? new URLSearchParams(fields).toString() : null;
  const request = new Request(`https://example.test${addressOf("/my-parcel", page)}`, {
    method: fields ? "POST" : "GET",
    body,
    headers: {
      cookie,
      "sec-fetch-site": "same-origin",
      "x-forwarded-for": "10.0.0.1, 41.90.1.1",
      ...(body === null
        ? {}
        : {
            "content-type": "application/x-www-form-urlencoded",
            "content-length": String(body.length),
          }),
    },
  });
  const { port, cookie: kept } = serverPort({
    request,
    settings: () => settings,
    fetch: send,
    now: NOW,
    newKey: () => "new-key",
    linkToken: page === "link" ? LINK : null,
  });
  const answer = await respond(request, page, {
    port,
    now: NOW,
    href: (to, step) => addressOf("/my-parcel", to, step),
    newKey: () => "new-key",
  });
  return { answer, html: await answer.text(), kept: kept(), send };
}

const looking = { do: "find", number: NUMBER, digits: "0000" };
const open = `${PARCEL_COOKIE}=${TOKEN}`;

describe("finding a parcel on the server", () => {
  test("keeps the token where no script reads it, and shows it nowhere", async () => {
    const { answer, html, kept, send } = await visit(
      "find",
      { "POST /my-parcel/open": () => Response.json(matched) },
      { fields: looking },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
    expect(kept).toBe(
      `__Host-parcel=${TOKEN}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=2592000`,
    );
    expect(html + answer.headers.get("location")).not.toContain(TOKEN);
    const headers = new Headers(send.mock.calls[0]?.[1]?.headers);
    expect(headers.get("X-Forwarded-For")).toBe("41.90.1.1");
    expect(headers.get("Authorization")).toBeNull();
  });

  test("takes the number out of a whole message", async () => {
    const { send } = await visit(
      "find",
      { "POST /my-parcel/open": () => Response.json(matched) },
      { fields: { ...looking, number: "Njeri: parcel 4821 7093 44156 is on its way. 0712345678" } },
    );
    expect(JSON.parse(String(send.mock.calls[0]?.[1]?.body))).toEqual({
      number: NUMBER,
      digits: "0000",
    });
  });

  test("says how many tries are left, and keeps what was typed", async () => {
    const { html, kept } = await visit(
      "find",
      { "POST /my-parcel/open": () => Response.json({ result: "no_match", tries_left: 3 }) },
      { fields: looking },
    );
    expect(html).toContain("You can try 3 more times.");
    expect(html).toContain(NUMBER);
    expect(kept).toBeNull();
  });

  test("says until when it is locked", async () => {
    const { answer, html } = await visit(
      "find",
      { "POST /my-parcel/open": () => refused(429, "too_many_tries", { "Retry-After": "900" }) },
      { fields: looking },
    );
    expect(answer.status).toBe(429);
    expect(html).toContain("Try again after 14:21");
  });

  test("names the day when it stays locked until tomorrow", async () => {
    const { html } = await visit(
      "find",
      { "POST /my-parcel/open": () => refused(429, "too_many_tries", { "Retry-After": "86000" }) },
      { fields: looking },
    );
    expect(html.replaceAll("\u00a0", " ")).toMatch(
      /ry again after Thursday 1 January,? (?:at )?13:59/,
    );
  });

  test.each([
    ["an error", () => refused(500, "internal_error")],
    ["a page of a proxy", () => new Response("<html>bad gateway</html>", { status: 502 })],
    ["a refusal nobody expected", () => refused(422, "validation_failed")],
  ])("%s is a failure that can be tried again", async (_, answers) => {
    const { html, answer } = await visit(
      "find",
      { "POST /my-parcel/open": answers },
      { fields: looking },
    );
    expect(answer.status).toBe(503);
    expect(html).toContain("We could not look for your parcel");
  });
});

describe("a browser that opened a parcel", () => {
  test("sends its token, and forgets one that has ended", async () => {
    const { answer, kept, send } = await visit(
      "parcel",
      {
        "GET /my-parcel": () =>
          Response.json({ as_of: "2025-12-31T11:06:00Z", standing: "nobody" }),
      },
      { cookie: open },
    );
    expect(new Headers(send.mock.calls[0]?.[1]?.headers).get("Authorization")).toBe(
      `Bearer ${TOKEN}`,
    );
    expect(answer.headers.get("location")).toBe("/my-parcel");
    expect(kept).toContain("__Host-parcel=; ");
    expect(kept).toContain("Max-Age=0");
  });

  test("sees only that a parcel exists when somebody else was first", async () => {
    const { html } = await visit(
      "parcel",
      {
        "GET /my-parcel": () => Response.json({ as_of: "2025-12-31T11:06:00Z", standing: "link" }),
        "GET /my-parcel/glimpse": () =>
          Response.json({ as_of: "2025-12-31T11:06:00Z", progress: "waiting" }),
      },
      { cookie: open },
    );
    expect(html).toContain("14:06");
    expect(html).toContain("Last 4 digits");
  });

  test("a cookie that is no token is not sent on", async () => {
    const { send } = await visit("parcel", {}, { cookie: `${PARCEL_COOKIE}=a b; x=1` });
    expect(send).not.toHaveBeenCalled();
  });
});

describe("a link from the seller", () => {
  test("opens nothing when a message app loads it", async () => {
    const { html, send } = await visit("link", {});
    expect(html).toContain("Open my parcel");
    expect(send).not.toHaveBeenCalled();
    expect(html).not.toContain(LINK);
  });

  test("opens when somebody presses", async () => {
    const { answer, kept } = await visit(
      "link",
      { "POST /my-parcel/link": () => Response.json({ ...matched, standing: "reader" }) },
      { fields: { do: "openIt" } },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
    expect(kept).toContain(TOKEN);
  });

  test("that is dead leads to the form", async () => {
    const { answer } = await visit(
      "link",
      { "POST /my-parcel/link": () => refused(404, "link_not_found") },
      { fields: { do: "openIt" } },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel?step=old-link");
  });

  test("pressed twice is opened once, and says nothing is wrong", async () => {
    const { answer } = await visit(
      "link",
      {
        "GET /my-parcel": () =>
          Response.json({ as_of: "2025-12-31T11:06:00Z", standing: "reader" }),
        "POST /my-parcel/link": () => refused(409, "response_not_kept"),
      },
      { fields: { do: "openIt", key: "key-of-the-form" }, cookie: open },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
  });

  test("is the only address with a second part", () => {
    expect(pageAt(["open", LINK])).toBe("link");
    expect(linkTokenIn(["open", LINK])).toBe(LINK);
    expect(linkTokenIn(["open", "../../x"])).toBeNull();
    expect(pageAt(["code", LINK])).toBeNull();
    expect(pageAt(["open", LINK, "x"])).toBeNull();
  });
});
