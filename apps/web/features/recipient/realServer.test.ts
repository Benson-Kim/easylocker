import { describe, expect, test } from "vitest";

import { proxySettings } from "../../lib/bff/settings";
import { addressOf } from "./address";
import { respond } from "./respond";
import { serverPort } from "./serverPort";
import type { PageId } from "./view";

/**
 * The pages as they are, against a server that really runs. `FIELD_REAL_SERVER` is its address and
 * `FIELD_REAL_STEPS` that of whoever moves its clock and plays the other people.
 */
const { FIELD_REAL_SERVER: server, FIELD_REAL_STEPS: steps } = process.env;
const settings = proxySettings({
  API_BASE_URL: server ?? "",
  WEB_ORIGIN: "https://example.test",
  WEB_TRUSTED_PROXIES: "1",
});

async function step<Answer>(name: string, body: object = {}): Promise<Answer> {
  const answer = await fetch(`${steps}/${name}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const said: unknown = await answer.json();
  if (!answer.ok) throw new Error(`${name}: ${JSON.stringify(said)}`);
  return said as Answer;
}

interface Drawn {
  title: string;
  words: string;
  html: string;
}

/** One browser. It follows where a press leads, as every browser does. */
function browser() {
  let cookie = "";
  const visit = async (page: PageId, fields?: Record<string, string>): Promise<Drawn> => {
    const body = fields
      ? new URLSearchParams({ key: crypto.randomUUID(), ...fields }).toString()
      : null;
    const request = new Request(`https://example.test${addressOf("/my-parcel", page)}`, {
      method: body === null ? "GET" : "POST",
      body,
      headers: {
        cookie,
        "sec-fetch-site": "same-origin",
        "x-forwarded-for": "41.90.1.1",
        ...(body === null
          ? {}
          : {
              "content-type": "application/x-www-form-urlencoded",
              "content-length": String(body.length),
            }),
      },
    });
    const { ms: now } = await step<{ ms: number }>("now");
    const tools = { request, settings: () => settings, fetch, now, linkToken: null };
    const newKey = () => crypto.randomUUID();
    const { port, cookie: kept } = serverPort({ ...tools, newKey });
    const answer = await respond(request, page, {
      port,
      now,
      href: (to, at) => addressOf("/my-parcel", to, at),
      newKey,
    });
    cookie = kept()?.split(";")[0] ?? cookie;
    const onward = answer.headers.get("location");
    if (onward) return follow(onward);
    const html = await answer.text();
    const main = /<main[^>]*>([\s\S]*)<\/main>/.exec(html)?.[1] ?? "";
    const words = main.replace(/<[^>]+>/g, " ").replace(/[\s\u00a0]+/g, " ");
    return { title: /<h1[^>]*>(.*?)<\/h1>/s.exec(html)?.[1] ?? "", words, html };
  };
  const follow = (onward: string) => {
    const path = new URL(onward, "https://example.test").pathname;
    const page = PAGES.find((one) => addressOf("/my-parcel", one) === path);
    if (!page) throw new Error(`nothing at ${path}`);
    return visit(page);
  };
  return {
    visit,
    open: (number: string) => visit("find", { do: "find", number, digits: "5678" }),
    /** Types the code that was sent to the phone for what was pressed. */
    prove: async (page: PageId, pressed: string, more: Record<string, string> = {}) => {
      const { text } = await step<{ text: string }>("last_text", { words: "on our page to" });
      const code = /type (\d{6})/.exec(text)?.[1] ?? "";
      const pressedKey = crypto.randomUUID();
      return visit(page, { do: "typeProof", pressed, pressedKey, code, ...more });
    },
  };
}
const PAGES = ["find", "parcel", "collect", "time", "payment", "refuse", "someone"] as const;

interface Waiting {
  parcel: string;
  number: string;
}
const waiting = (body: object = {}) => step<Waiting>("waiting", body);

describe("a buyer's pages and the server", () => {
  test("a refusal that the shop wrote down is denied, and then waits for a person", async () => {
    const { parcel, number } = await waiting();
    const buyer = browser();
    expect((await buyer.open(number)).title).toContain("Your parcel is at");
    await step("shop_refuses", { parcel });
    await step("texts");
    const told = await buyer.visit("parcel");
    expect(told.title).toBe("We were told that you do not want your parcel");
    expect(told.words).toContain("Say so before");
    const denied = await buyer.visit("parcel", { do: "deny" });
    expect(denied.title).toBe("You said that you did not refuse it. We are checking");
    expect(denied.html).not.toContain('value="deny"');
    expect(denied.words).toContain("You said that you did not refuse it");
  });

  test("more time is given once for a day that was shown", async () => {
    const { number } = await waiting();
    const buyer = browser();
    await buyer.open(number);
    const offer = await buyer.visit("time");
    expect(offer.title).toBe("Do you need more time?");
    const seen = /name="seen" value="([^"]+)"/.exec(offer.html)?.[1] ?? "";
    expect((await buyer.visit("time", { do: "ask", seen })).words).toContain("1 more time");
    expect((await buyer.visit("time", { do: "ask", seen })).words).toContain("1 more time");
  });

  test("goods that are not named are named once the phone was checked", async () => {
    const { number } = await waiting({
      booking: { contents: "2 lace sets", is_discreet: true, pay_on_delivery: "1500.00" },
      payee: { kind: "TILL", till: "55501", registered_name: "Mboga Fashions" },
    });
    const buyer = browser();
    const before = await buyer.open(number);
    const payment = await buyer.visit("payment");
    for (const { words } of [before, payment]) expect(words).not.toMatch(/lace sets|Mboga|55501/);
    expect(payment.words).toContain("You pay KES 1,500. To whom?");
    const asked = await buyer.visit("parcel", { do: "seeNames" });
    expect(asked.title).toBe("Show that you have the phone");
    const after = await buyer.prove("parcel", "seeNames");
    expect(after.words).toMatch(/Mama Mboga.*2 lace sets/);
    expect((await buyer.visit("payment")).words).toContain("55501");
  });

  test("I have paid is asked of the seller, and their answer is on the page", async () => {
    const { parcel, number } = await waiting({
      booking: { pay_on_delivery: "1500.00" },
      payee: { kind: "TILL", till: "55501", registered_name: "Mboga Fashions" },
    });
    const buyer = browser();
    await buyer.open(number);
    expect((await buyer.visit("payment")).words).toContain("55501");
    expect((await buyer.visit("payment", { do: "sayPaid" })).title).toMatch(/^We are waiting for/);
    await step("seller_answers", { parcel, answer: "confirm" });
    expect((await buyer.visit("payment")).title).toMatch(/has your money$/);
  });

  test("somebody else may collect only after the phone was checked", async () => {
    const { number } = await waiting();
    const buyer = browser();
    await buyer.open(number);
    const name = "Mary Wanjiku";
    expect((await buyer.visit("someone", { do: "allow", name })).title).toBe(
      "Show that you have the phone",
    );
    expect((await buyer.prove("someone", "allow", { name })).title).toBe(
      "Mary Wanjiku may collect your parcel",
    );
  });
});
