import { describe, expect, test, vi } from "vitest";

import { proxySettings } from "../../lib/bff/settings";
import { addressOf, linkTokenIn, pageAt } from "./address";
import { respond } from "./respond";
import { PARCEL_COOKIE, serverPort } from "./serverPort";
import type { PageId, Step } from "./view";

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
  {
    fields,
    cookie = "",
    step = {},
  }: { fields?: Record<string, string>; cookie?: string; step?: Step } = {},
) {
  const send = vi.fn<typeof fetch>(async (input, init) => {
    const { pathname } = new URL(String(input));
    const answer = server[`${init?.method} ${pathname}`];
    if (!answer) throw new Error(`nobody answers ${init?.method} ${pathname}`);
    return answer();
  });
  const body = fields ? new URLSearchParams(fields).toString() : null;
  const request = new Request(`https://example.test${addressOf("/my-parcel", page, step)}`, {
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
  is_sealed: false,
  sealed_goods: null,
  names_withheld: false,
  wait: { until: "2026-01-02T15:00:00Z", days_left: null },
  expected_on: null,
  is_late: false,
  accepted_at: null,
  missed: null,
  refusal: null,
  refusal_in_doubt: false,
  object_until: null,
  refused_early_at: null,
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
      {
        status: "EXPIRED",
        wait: null,
        refusal: { at: "2025-12-31T10:00:00Z", by_themselves: false },
      },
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

describe("deciding with the phone", () => {
  const holder = {
    "GET /my-parcel": () =>
      Response.json({ as_of: waiting.as_of, standing: "owner", holds_the_phone: true }),
  };
  const ok = () => Response.json({ done: true });
  const parcelIs = (more: object = {}) => ({
    "GET /my-parcel/parcel": () => Response.json({ ...waiting, ...more }),
  });
  const sentTo = (send: Awaited<ReturnType<typeof visit>>["send"], path: string) =>
    send.mock.calls
      .filter(([input]) => new URL(String(input)).pathname === `/my-parcel${path}`)
      .map(([, init]) => ({
        body: JSON.parse(String(init?.body)) as Record<string, unknown>,
        key: new Headers(init?.headers).get("idempotency-key"),
      }));
  const refusing = { do: "notOrdered", key: "key-1" };

  test("one press asks for the code, and nothing is refused before it was typed", async () => {
    const { html, send } = await visit(
      "refuse",
      { ...owner, ...parcelIs(), "POST /my-parcel/phone-checks": ok },
      { cookie: open, fields: refusing },
    );
    expect(heading(html)).toBe("Show that you have the phone");
    expect(sentTo(send, "/phone-checks").map(({ body }) => body)).toEqual([
      { wish: "refuse", language: "en" },
    ]);
    expect(sentTo(send, "/refuse")).toEqual([]);
    expect(html).toContain('name="pressed" value="notOrdered"');
    expect(html).toContain('name="pressedKey" value="key-1"');
  });

  test("the right code does what was pressed, once and under its own key", async () => {
    let isHolder = false;
    const { answer, send } = await visit(
      "refuse",
      {
        ...parcelIs(),
        "GET /my-parcel": () => (isHolder ? holder : owner)["GET /my-parcel"](),
        "POST /my-parcel/phone-checks/answer": () => {
          isHolder = true;
          return Response.json({ ...matched, visit_token: null });
        },
        "POST /my-parcel/refuse": ok,
      },
      {
        cookie: open,
        fields: { do: "typeProof", pressed: "notOrdered", pressedKey: "key-1", code: "482 916" },
      },
    );
    expect([answer.status, answer.headers.get("location")]).toEqual([303, "/my-parcel/refuse"]);
    expect(sentTo(send, "/phone-checks/answer")[0]?.body).toEqual({ code: "482916" });
    expect(sentTo(send, "/refuse")).toEqual([{ body: { reason: "NOT_ORDERED" }, key: "key-1" }]);
  });

  test("a wrong code keeps what was pressed and refuses nothing", async () => {
    const { html, send } = await visit(
      "refuse",
      {
        ...owner,
        ...parcelIs(),
        "POST /my-parcel/phone-checks/answer": () =>
          Response.json({ result: "no_match", standing: null, tries_left: 3, visit_token: null }),
      },
      {
        cookie: open,
        fields: { do: "typeProof", pressed: "notOrdered", pressedKey: "key-1", code: "000000" },
      },
    );
    expect(html).toContain("You can try 3 more times");
    expect(html).toContain('name="pressed" value="notOrdered"');
    expect(sentTo(send, "/refuse")).toEqual([]);
  });

  test("another code is asked for in the same words as the first", async () => {
    const { html, send } = await visit(
      "someone",
      {
        ...owner,
        "POST /my-parcel/phone-checks": ok,
      },
      {
        cookie: open,
        fields: { do: "sendProof", pressed: "allow", pressedKey: "key-1", name: "Mary Wanjiku" },
      },
    );
    expect(sentTo(send, "/phone-checks")[0]?.body).toEqual({
      wish: "other_collector",
      language: "en",
    });
    expect(html).toContain('name="name" value="Mary Wanjiku"');
    expect(html).toContain("If another SMS can be sent today");
  });

  test("whoever typed it once is not asked again", async () => {
    const { answer, send } = await visit(
      "refuse",
      { ...holder, ...parcelIs(), "POST /my-parcel/refuse": ok },
      { cookie: open, fields: { do: "changedMind", key: "key-2" } },
    );
    expect(answer.status).toBe(303);
    expect(sentTo(send, "/phone-checks")).toEqual([]);
    expect(sentTo(send, "/refuse")[0]?.body).toEqual({ reason: "CHANGED_MIND" });
  });

  test("a locked number opens with the phone", async () => {
    const locked = await visit(
      "find",
      { "POST /my-parcel/open": () => refused(429, "too_many_tries", { "Retry-After": "600" }) },
      { fields: looking },
    );
    expect(locked.html).toContain('value="askToOpen"');
    expect(locked.html).not.toContain('value="0000"');
    const asked = await visit(
      "find",
      { "POST /my-parcel/phone-checks/locked-number": () => Response.json({ check_token: LINK }) },
      { fields: { do: "askToOpen", number: NUMBER } },
    );
    expect(sentTo(asked.send, "/phone-checks/locked-number")[0]?.body).toEqual({
      number: NUMBER,
      language: "en",
    });
    expect(asked.html).toContain(`name="asked" value="${LINK}"`);
    expect(asked.html).toContain("If this parcel number is right");
    const opened = await visit(
      "find",
      { "POST /my-parcel/phone-checks/locked-number/answer": () => Response.json(matched) },
      { fields: { do: "openWithProof", number: NUMBER, asked: LINK, code: "482916" } },
    );
    expect(opened.answer.headers.get("location")).toBe("/my-parcel/parcel");
    expect(opened.kept).toContain(TOKEN);
  });

  test.each([
    [{ status: "BOOKED", wait: null }, "You did not order this?"],
    [{}, "You do not want this parcel?"],
    [{ status: "IN_TRANSIT", wait: null }, "It has already left the seller"],
    [
      { status: "CANCELLED", wait: null, refused_early_at: "2025-12-31T10:00:00Z" },
      "Refused. It will not be sent",
    ],
    [
      { status: "EXPIRED", refusal: { at: "2025-12-31T10:00:00Z", by_themselves: true } },
      "Refused. It goes back to the seller",
    ],
  ])("refusing says what is possible: %j", async (more, title) => {
    const { html } = await visit("refuse", { ...holder, ...parcelIs(more) }, { cookie: open });
    expect(heading(html)).toBe(title);
  });

  test("a name that is none comes back to be corrected", async () => {
    const { answer, html } = await visit(
      "someone",
      {
        ...holder,
        ...parcelIs(),
        "GET /my-parcel/collector": () =>
          Response.json({
            as_of: waiting.as_of,
            name: null,
            since: null,
            removed_at: null,
            code_was_replaced: false,
            can_be_named: true,
          }),
        "POST /my-parcel/collector": () => refused(422, "invalid_name"),
      },
      { cookie: open, fields: { do: "allow", name: "Mary www.x.co" } },
    );
    expect(answer.status).toBe(200);
    expect(html).toContain("Write at least two names");
  });

  test("what we sent is listed by kind, and without a parcel only the advice is there", async () => {
    const messages = {
      "GET /my-parcel/messages": () =>
        Response.json({
          as_of: waiting.as_of,
          items: [
            { kind: "phone_check", at: "2025-12-31T10:00:00Z" },
            { kind: "something_new", at: "2025-12-31T09:00:00Z" },
          ],
        }),
    };
    const listed = await visit(
      "realSms",
      { ...owner, ...parcelIs(), ...messages },
      { cookie: open },
    );
    expect(listed.html).toContain("It is not the code to collect");
    expect(listed.html).toContain("Another message about this parcel");
    expect((await visit("realSms", {})).html).toContain("Find your parcel first");
  });
});

test("what was refused at the shop still lies there", async () => {
  const refusal = { at: waiting.as_of, by_themselves: true };
  const { html } = await see("parcel", { status: "EXPIRED", refusal });
  expect(html).toContain("Collect it at");
  expect(html).not.toContain("Going to");
});

describe("the badge and the title say the same", () => {
  const badgeIn = (html: string) =>
    /<span class="tag[^"]*"[^>]*>(?:<svg.*?<\/svg>)?(.*?)<\/span>/s.exec(html)?.[1];
  test.each([
    [{ status: "EXPIRED", refusal: { at: waiting.as_of, by_themselves: false } }, "Refused"],
    [{ status: "IN_TRANSIT", refusal: { at: waiting.as_of, by_themselves: false } }, "Refused"],
    [{ place: { ...place, is_silent: true } }, "Last known at the shop"],
    [{ status: "EXPIRED", wait: null }, "Expired"],
    [{}, "At pickup point"],
  ])("%j", async (more, badge) => {
    expect(badgeIn((await see("parcel", more)).html)).toContain(badge);
  });
});

describe("more time", () => {
  const seen = "2026-12-31T18:00:00.123456Z";
  const isOwner = { "GET /my-parcel": () => Response.json({ standing: "owner" }) };
  const none = {
    was_given: false,
    last_day: null,
    new_last_day: null,
    times_left: 0,
    not_possible: null,
  };
  const offered = {
    ...none,
    last_day: seen,
    new_last_day: "2027-01-02T18:00:00.123456Z",
    times_left: 2,
  };
  const says = (more: object, parcel: object = {}) => ({
    ...isOwner,
    "GET /my-parcel/parcel": () => Response.json({ ...waiting, ...parcel }),
    "GET /my-parcel/more-time": () => Response.json({ as_of: waiting.as_of, ...none, ...more }),
  });
  const press = { do: "ask", key: "key-1", seen };

  test("the last day goes back exactly as the server said it", async () => {
    const { html } = await visit("time", says(offered), { cookie: open });
    expect(heading(html)).toBe("Do you need more time?");
    expect(html).toContain(`name="seen" value="${seen}"`);
    expect(html).toContain("2 more times");
    const { answer, send } = await visit(
      "time",
      { ...isOwner, "POST /my-parcel/more-time": () => Response.json({ done: true }) },
      { cookie: open, fields: press },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/more-time?step=given");
    const write = send.mock.calls.find(([, init]) => init?.method === "POST");
    expect(JSON.parse(String(write?.[1]?.body))).toEqual({ last_day: seen });
    expect(new Headers(write?.[1]?.headers).get("idempotency-key")).toBe("key-1");
  });

  test.each([409, 422])("a refusal of %i leads to the page that says why", async (status) => {
    const { answer } = await visit(
      "time",
      { ...isOwner, "POST /my-parcel/more-time": () => refused(status, "place_is_full") },
      { cookie: open, fields: press },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/more-time");
  });

  test("an address alone does not say that time was given", async () => {
    const step = { step: "given" };
    const before = await visit("time", says(offered), { cookie: open, step });
    expect(heading(before.html)).toBe("Do you need more time?");
    const after = await visit("time", says({ ...offered, was_given: true }), {
      cookie: open,
      step,
    });
    expect(heading(after.html)).toContain("You now have until");
    expect(after.html).toContain("I need even more time");
    const most = says({ was_given: true, not_possible: "no_more_time" });
    const last = await visit("time", most, { cookie: open, step });
    expect(heading(last.html)).toContain("You now have until");
    expect(last.html).not.toContain("I need even more time");
  });

  test.each([
    ["goes_back", { goes_back: true, status: "RETURNING" }, "It goes back to"],
    ["goes_back", { status: "EXPIRED" }, "The time to collect has passed"],
    ["not_waiting", { status: "IN_TRANSIT", wait: null }, "It is not waiting at a shop yet"],
    ["refused", {}, "We were told that you do not want it"],
    ["in_doubt", {}, "We are finding out where your parcel is"],
    ["time_stands_still", { wait: { until: null, days_left: 2 } }, "You do not need more time now"],
    ["place_is_closing", {}, "The shop stops keeping parcels"],
    ["no_more_time", {}, "You already have the most time we can give"],
    ["place_is_full", {}, "The shop cannot keep it longer"],
  ])("%s has words of its own: %#", async (not_possible, parcel, title) => {
    const { answer, html } = await visit("time", says({ not_possible }, parcel), { cookie: open });
    expect(answer.status).toBe(200);
    expect(heading(html)).toContain(title);
    expect(html).not.toContain('name="seen"');
  });

  test("a parcel that was handed over leads back to its page", async () => {
    const parcel = { status: "DELIVERED", wait: null };
    const { answer } = await visit("time", says({ not_possible: "not_waiting" }, parcel), {
      cookie: open,
    });
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
  });
});

describe("paying the seller", () => {
  const till = { kind: "TILL", number: "55501", ends_in: "01", name: "Njeri Fabrics" };
  const paid = {
    as_of: waiting.as_of,
    amount: "1500.00",
    currency: "KES",
    status: "EXPECTED",
    when: "now",
    name_withheld: false,
    pay_to: till,
    claim: null,
    answered_at: null,
    may_say_paid: true,
    money_back: null,
  };
  const claim = {
    at: "2025-12-31T11:00:00Z",
    seller_asked_at: null,
    seller_reminded_at: null,
    remind_at: "2025-12-31T11:07:00Z",
    wait_until: "2025-12-31T11:15:00Z",
    support_asks_at: "2026-01-01T11:00:00Z",
    wait_ended_at: null,
  };
  const says = (more: object, parcel: object = {}) => ({
    "GET /my-parcel": () => Response.json({ standing: "owner" }),
    "GET /my-parcel/parcel": () => Response.json({ ...waiting, ...parcel }),
    "GET /my-parcel/payment": () => Response.json({ ...paid, ...more }),
  });
  const page = async (more: object, parcel: object = {}) =>
    (await visit("payment", says(more, parcel), { cookie: open })).html;

  test("names the till, and that nobody checked the name", async () => {
    const html = await page({});
    expect(heading(html)).toBe("Paying Njeri Fabrics");
    expect(html).toContain("55501");
    expect(html).toContain("We have not checked it");
    expect(html).toContain('value="sayPaid"');
  });

  test("a phone number that takes payments is not written out", async () => {
    const html = await page({ pay_to: { ...till, kind: "POCHI", number: null, ends_in: "99" } });
    expect(html).toContain("ends in 99");
    expect(html).toContain("The staff show you the whole number");
  });

  test("before it is there nobody is told where to pay", async () => {
    const more = { when: "not_yet", pay_to: null, may_say_paid: false };
    const html = await page(more, { status: "IN_TRANSIT", wait: null });
    expect(heading(html)).toMatch(/^You pay KES\s1,500 to/);
    expect(html).toContain("Do not pay anyone who asks for the money before");
    expect(html).not.toContain('value="sayPaid"');
  });

  test("one press asks the seller, once for each key", async () => {
    const { answer, send } = await visit(
      "payment",
      { ...says({}), "POST /my-parcel/payment/said-paid": () => Response.json({ done: true }) },
      { cookie: open, fields: { do: "sayPaid", key: "key-1" } },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/pay-the-seller");
    const write = send.mock.calls.find(([, init]) => init?.method === "POST");
    expect(new Headers(write?.[1]?.headers).get("idempotency-key")).toBe("key-1");
  });

  test("it says that the seller was asked only once somebody was", async () => {
    const claimed = { status: "CLAIMED_PAID", pay_to: null, may_say_paid: false };
    expect(await page({ ...claimed, claim })).toContain("We are asking the seller now");
    const told = { ...claim, seller_asked_at: "2025-12-31T11:01:00Z" };
    expect(await page({ ...claimed, claim: told })).toContain("We asked the seller at 14:01");
  });

  test("the days are said to stand still only while they do", async () => {
    const claimed = { status: "CLAIMED_PAID", pay_to: null, may_say_paid: false };
    const late = { ...claim, at: "2025-12-31T10:30:00Z", wait_until: "2025-12-31T10:45:00Z" };
    expect(await page({ ...claimed, claim: late })).toContain("The days are not counted");
    const over = await page({
      ...claimed,
      claim: { ...late, wait_ended_at: "2025-12-31T11:00:00Z" },
    });
    expect(over).toContain("The days are counted again");
    expect(over).not.toContain("The days are not counted");
    const disputed = await page({ status: "DISPUTED", answered_at: "2025-12-31T11:00:00Z" });
    expect(disputed).toContain("The days are counted again");
    expect(disputed).toContain("I looked, and I have paid");
  });

  test("a parcel with nothing to pay leads back to its page", async () => {
    const { answer } = await visit(
      "payment",
      { ...says({}), "GET /my-parcel/payment": () => refused(409, "nothing_to_pay") },
      { cookie: open },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
  });
});

describe("a parcel whose seller asked for no names", () => {
  const unnamed = {
    seller: null,
    contents: null,
    sealed_goods: null,
    is_sealed: true,
    names_withheld: true,
  };
  const isOwner = { "GET /my-parcel": () => Response.json({ standing: "owner" }) };
  const parcel = (more: object = {}) => ({
    ...isOwner,
    "GET /my-parcel/parcel": () => Response.json({ ...waiting, ...unnamed, ...more }),
  });

  test("is a parcel from the seller, and says how to see more", async () => {
    const { html } = await visit("parcel", parcel({ status: "READY", wait: null }), {
      cookie: open,
    });
    expect(heading(html)).toBe("The seller is sending you a parcel");
    expect(html).toContain("The seller asked us not to write it here");
    expect(html).toContain('value="seeNames"');
    expect(html).not.toMatch(/>From<|>What it is</);
    const swahili = await visit("parcel", parcel({ status: "READY", wait: null }), {
      cookie: `${open}; language=sw`,
    });
    expect(heading(swahili.html)).toBe("Muuzaji anakutumia kifurushi");
  });

  test("one press sends the code, and the right one leads back to the page", async () => {
    const asked = await visit(
      "parcel",
      { ...parcel(), "POST /my-parcel/phone-checks": () => Response.json({ done: true }) },
      { cookie: open, fields: { do: "seeNames", key: "key-1" } },
    );
    expect(heading(asked.html)).toBe("Show that you have the phone");
    const write = asked.send.mock.calls.find(([, init]) => init?.method === "POST");
    expect(JSON.parse(String(write?.[1]?.body))).toEqual({ wish: "see", language: "en" });
    let isHolder = false;
    const typed = await visit(
      "parcel",
      {
        "GET /my-parcel": () => Response.json({ standing: "owner", holds_the_phone: isHolder }),
        "POST /my-parcel/phone-checks/answer": () => {
          isHolder = true;
          return Response.json({ ...matched, visit_token: null });
        },
      },
      {
        cookie: open,
        fields: { do: "typeProof", pressed: "seeNames", pressedKey: "key-1", code: "482916" },
      },
    );
    expect(typed.answer.headers.get("location")).toBe("/my-parcel/parcel");
  });

  test("still says how much is to be paid, and where to see to whom", async () => {
    const paid = {
      as_of: waiting.as_of,
      amount: "1500.00",
      currency: "KES",
      status: "EXPECTED",
      when: "now",
      name_withheld: true,
      pay_to: null,
      claim: null,
      answered_at: null,
      may_say_paid: true,
      money_back: null,
    };
    const { html } = await visit(
      "payment",
      { ...parcel(), "GET /my-parcel/payment": () => Response.json(paid) },
      { cookie: open },
    );
    expect(heading(html)).toBe("Paying the seller");
    expect(html).toMatch(/1,500/);
    expect(html).toContain("The staff show it to you at the shop");
    expect(html).not.toContain("We do not know where");
  });
});

describe("a refusal that somebody else wrote down", () => {
  const refusal = { at: "2025-12-31T10:50:00Z", reason: "NOT_ORDERED", by_themselves: false };
  const step = (kind: string, at: string) => ({ kind, at, spot: null, is_confirmed: true });
  const refusedAt = step("REFUSED", refusal.at);
  const DENY = 'value="deny"';

  test.each([
    ["was only written down", {}, [], "We were told that you do not want your parcel", true],
    ["nobody could show", { refusal_in_doubt: true }, [], "We are checking whether you", true],
    [
      "they denied",
      { refusal_in_doubt: true },
      [step("REFUSAL_DENIED", "2025-12-31T11:00:00Z")],
      "You said that you did not refuse it",
      false,
    ],
    [
      "is true after all",
      {},
      [
        step("REFUSAL_TRUE", "2025-12-31T11:03:00Z"),
        step("REFUSAL_DENIED", "2025-12-31T11:00:00Z"),
      ],
      "We checked: this parcel was refused",
      false,
    ],
    [
      "came again after an earlier one was denied",
      {},
      [refusedAt, step("REFUSAL_DENIED", "2025-12-31T10:00:00Z")],
      "We were told that you do not want your parcel",
      true,
    ],
  ])("that %s", async (_, more, steps, title, mayDeny) => {
    const { html } = await see("parcel", { refusal, ...more, steps: [...steps, refusedAt] });
    expect(heading(html)).toContain(title);
    expect(html.includes(DENY)).toBe(mayDeny);
  });

  test("says until when they can object", async () => {
    const { html } = await see("parcel", { refusal, object_until: "2025-12-31T12:00:00Z" });
    expect(html).toContain("15:00");
  });

  test("is denied with one press, also from a link", async () => {
    const { answer, send } = await visit(
      "parcel",
      {
        "GET /my-parcel": () => Response.json({ standing: "reader" }),
        "POST /my-parcel/not-refused": () => Response.json({ done: true }),
      },
      { cookie: open, fields: { do: "deny", key: "key-1" } },
    );
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
    const write = send.mock.calls.find(([, init]) => init?.method === "POST");
    expect(new Headers(write?.[1]?.headers).get("idempotency-key")).toBe("key-1");
  });
});
