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

const waiting = {
  as_of: "2025-12-31T11:05:00Z",
  number: NUMBER,
  seller: "Njeri Fabrics",
  contents: "2 dresses",
  status: "AT_POINT",
  goes_back: false,
  is_in_doubt: false,
  is_code_locked: false,
  place: {
    name: "Mama Njeri Shop",
    area: "Thika",
    landmark: "Next to the petrol station",
    days: [{ on: "2025-12-31", hours: [{ opens: "08:00", closes: "18:00" }], is_unusual: false }],
    gives_out: true,
    out_since: null,
    last_heard_at: "2025-12-31T11:00:00Z",
    is_silent: false,
  },
  door: null,
  money: null,
  sealed_goods: null,
  wait: { until: "2026-01-02T15:00:00Z", days_left: null },
  expected_on: null,
  is_late: false,
  accepted_at: null,
  missed: null,
  refused_at: null,
  steps: [
    {
      kind: "AT_POINT",
      at: "2025-12-31T06:10:00Z",
      spot: { name: "Mama Njeri Shop", area: "Thika" },
      is_confirmed: true,
    },
    { kind: "BOOKED", at: "2025-12-27T07:05:00Z", spot: null, is_confirmed: true },
  ],
  has_earlier_steps: false,
};
const owner = {
  "GET /my-parcel": () => Response.json({ as_of: waiting.as_of, standing: "owner" }),
};
const see = (page: PageId, more: object = {}) =>
  visit(
    page,
    { ...owner, "GET /my-parcel/parcel": () => Response.json({ ...waiting, ...more }) },
    { cookie: open },
  );
const { place } = waiting;
const heading = (html: string) => /<h1[^>]*>(.*?)<\/h1>/s.exec(html)?.[1];

describe("the parcel on the server", () => {
  test("waits at its shop, with the day it has to be collected by", async () => {
    const { html } = await see("parcel");
    expect(heading(html)).toBe("Your parcel is at Mama Njeri Shop");
    expect(html).toContain("Friday 2 January");
    expect(html).toContain("Next to the petrol station");
  });

  test.each([
    ["the shop is out of use", { place: { ...place, gives_out: false } }, "Do not go to"],
    ["the code is locked", { is_code_locked: true }, "Call us before you go to"],
    ["nobody confirmed it", { is_in_doubt: true }, "Your parcel may be at"],
    ["the shop fell silent", { place: { ...place, is_silent: true } }, "Your parcel was at"],
    ["it goes back", { goes_back: true, wait: null }, "going back"],
    ["it lies in a locker", { status: "IN_LOCKER" }, "Your parcel is at Mama Njeri Shop"],
    [
      "somebody wrote that it is not wanted",
      { status: "EXPIRED", wait: null, refused_at: "2025-12-31T10:00:00Z" },
      "We were told that you do not want your parcel",
    ],
  ])("says so when %s", async (_, more, title) => {
    expect(heading((await see("parcel", more)).html)).toContain(title);
  });

  test.each([
    ["LEFT_EARLY", "could not finish the visit"],
    ["PAYMENT_NOT_ANSWERED", "the seller did not confirm it"],
    ["NOT_ANSWERING", "says nobody answered"],
  ])("a visit in vain is told as it was: %s", async (reason, words) => {
    const missed = { at: "2025-12-31T09:00:00Z", reason };
    const door = { area: "Kapsoya", near: "Blue gate" };
    const { html } = await see("parcel", {
      status: "IN_TRANSIT",
      place: null,
      wait: null,
      door,
      missed,
    });
    expect(html).toContain(words);
  });

  test("nobody is asked to pay again what they said they paid", async () => {
    const money = { amount: "1500.00", currency: "KES", state: "said_paid" };
    for (const page of ["parcel", "collect"] as const) {
      const { html } = await see(page, { money, wait: { until: null, days_left: 2 } });
      expect(html).toMatch(/do not pay again/i);
      expect(html).not.toContain("You pay the seller");
      expect(html).not.toContain("last day to collect your parcel");
    }
  });

  test("how to collect is asked for a parcel that has left the shop: back to the parcel", async () => {
    const { answer } = await see("collect", { status: "DELIVERED", wait: null });
    expect([answer.status, answer.headers.get("location")]).toEqual([303, "/my-parcel/parcel"]);
  });

  test("a visit that ended leads to the way in", async () => {
    const { answer } = await visit(
      "parcel",
      { ...owner, "GET /my-parcel/parcel": () => refused(401, "open_your_parcel_first") },
      { cookie: open },
    );
    expect([answer.status, answer.headers.get("location")]).toEqual([303, "/my-parcel"]);
  });
});

describe("the code on the server", () => {
  const press = (server: Server) =>
    visit("code", { ...owner, ...server }, { cookie: open, fields: { do: "send", key: "key-1" } });
  const state = (more: object) => ({
    "GET /my-parcel/code": () => Response.json({ as_of: waiting.as_of, ...more }),
  });

  test("goes out once under the key of the press", async () => {
    const { answer, send } = await press({ "POST /my-parcel/code": () => Response.json({}) });
    expect(answer.status).toBe(303);
    const [, sent] = send.mock.calls.find(([, init]) => init?.method === "POST") ?? [];
    expect(new Headers(sent?.headers).get("idempotency-key")).toBe("key-1");
  });

  test.each(["code_locked", "asked_too_often", "not_there_yet", "no_code_needed"])(
    "a refusal is told by the page that follows: %s",
    async (code) => {
      const { answer } = await press({ "POST /my-parcel/code": () => refused(409, code) });
      expect(answer.status).toBe(303);
    },
  );

  test("when no answer came, the same press can be repeated", async () => {
    const { html } = await press({
      "POST /my-parcel/code": () => {
        throw new TypeError("lost");
      },
    });
    expect(html).toContain('name="key" value="key-1"');
  });

  test.each([
    [{ kind: "sent", sent_at: "2025-12-31T11:04:00Z", arrival: "not_said" }, "Sent at 14:04"],
    [{ kind: "sent", sent_at: "2025-12-31T11:04:00Z", arrival: "failed" }, "did not reach"],
    [
      { kind: "too_often", times: 6, per: "day", again_at: "2025-12-31T18:00:00Z" },
      "6 times today",
    ],
    [{ kind: "locked" }, "Your code is locked"],
    [{ kind: "not_yet" }, "There is no code yet"],
    [{ kind: "cannot_send", reference: "E7K4 MQ29" }, "E7K4\u00a0MQ29"],
  ])("%j", async (answer, words) => {
    const { html } = await visit("code", { ...owner, ...state(answer) }, { cookie: open });
    expect(html).toContain(words);
  });
});
