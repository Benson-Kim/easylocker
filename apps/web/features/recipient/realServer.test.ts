import { describe, expect, test } from "vitest";

import { proxySettings } from "../../lib/bff/settings";
import { addressOf } from "./address";
import { respond } from "./respond";
import { serverPort } from "./serverPort";
import type { PageId, Step } from "./view";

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
function browser(send: typeof fetch = fetch) {
  let cookie = "";
  const visit = async (
    page: PageId,
    fields?: Record<string, string>,
    photos: readonly File[] = [],
    at: Step = {},
  ): Promise<Drawn> => {
    const [type, body] = fields ? await formOf(fields, photos) : [null, null];
    const request = new Request(`https://example.test${addressOf("/my-parcel", page, at)}`, {
      method: body === null ? "GET" : "POST",
      body,
      headers: {
        cookie,
        "sec-fetch-site": "same-origin",
        "x-forwarded-for": "41.90.1.1",
        ...(body === null
          ? {}
          : { "content-type": type, "content-length": String(body.byteLength) }),
      },
    });
    const { ms: now } = await step<{ ms: number }>("now");
    const tools = { request, settings: () => settings, fetch: send, now, linkToken: null };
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
    const { pathname, searchParams } = new URL(onward, "https://example.test");
    const page = PAGES.find((one) => addressOf("/my-parcel", one) === pathname);
    if (!page) throw new Error(`nothing at ${pathname}`);
    return visit(page, undefined, [], Object.fromEntries(searchParams));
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
const PAGES = [
  "find",
  "parcel",
  "collect",
  "time",
  "payment",
  "refuse",
  "someone",
  "report",
  "myReport",
] as const;

/** As a browser puts a form together, with files or without. */
async function formOf(
  fields: Record<string, string>,
  photos: readonly File[],
): Promise<[string, Uint8Array<ArrayBuffer>]> {
  const all = { key: crypto.randomUUID(), ...fields };
  const form = photos.length > 0 ? new FormData() : new URLSearchParams();
  for (const [name, value] of Object.entries(all)) form.append(name, value);
  if (form instanceof FormData) for (const photo of photos) form.append("photos", photo);
  const drawn = new Request("https://example.test", { method: "POST", body: form });
  return [drawn.headers.get("content-type") ?? "", new Uint8Array(await drawn.arrayBuffer())];
}

/** A small photo that says where, when and with which phone it was taken. */
const PHOTO =
  "/9j/4AAQSkZJRgABAQAAAQABAAD/4QB+RXhpZgAATU0AKgAAAAgAAwEPAAIAAAANAAAAMgESAAMAAAABAAYAAIglAAQAAAABAAAAQAAAAABOb2tpYSBTZWNyZXQAAAACAAEAAgAAAAJTAAAAAAIABQAAAAMAAABeAAAAAAAAAAEAAAABAAAAEQAAAAEAAAAfAAAAAf/+AA5Ob2tpYSBTZWNyZXT/2wBDABsSFBcUERsXFhceHBsgKEIrKCUlKFE6PTBCYFVlZF9VXVtqeJmBanGQc1tdhbWGkJ6jq62rZ4C8ybqmx5moq6T/2wBDARweHigjKE4rK06kbl1upKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKSkpKT/wAARCAAIABADASIAAhEBAxEB/8QAFgABAQEAAAAAAAAAAAAAAAAAAAEE/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/EABUBAQEAAAAAAAAAAAAAAAAAAAID/8QAGBEAAgMAAAAAAAAAAAAAAAAAAARBQoH/2gAMAwEAAhEDEQA/AMCgbMFErYf/2Q==";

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
    expect((await buyer.visit("time", { do: "ask", seen })).words).toContain("You now have until");
    await buyer.visit("time", { do: "ask", seen });
    expect((await buyer.visit("time")).words).toContain("1 more time");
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

  test("a report with a photo reaches a person without its position, and is answered", async () => {
    const { parcel, number } = await waiting();
    const buyer = browser();
    await buyer.open(number);
    const words = "The box holds <b>a brick</b>.";
    const asked = { do: "send", kind: "DAMAGED", words, share: "yes" };
    const strange = new File(["<svg/>"], "box.jpg", { type: "image/jpeg" });
    const refused = await buyer.visit("report", asked, [strange]);
    expect(refused.words).toContain("box.jpg was not added");
    const photo = new File([Buffer.from(PHOTO, "base64")], "box.jpg", { type: "image/jpeg" });
    const sent = await buyer.visit("report", asked, [photo]);
    expect(sent.title).toBe("We have your report");
    expect(sent.words).toMatch(/A person reads it By .* at the latest/);
    expect(sent.words).toContain("We do not hold the money for the goods.");
    expect((await buyer.visit("report", asked)).title).toMatch(/already have a report/);

    const locked = await buyer.visit("myReport");
    expect(locked.words).not.toContain("brick");
    await buyer.visit("myReport", { do: "see" });
    const mine = await buyer.prove("myReport", "see");
    expect(mine.title).toBe("We have your report");
    expect(mine.words).toContain("The box holds &lt;b&gt;a brick&lt;/b&gt;.");
    expect(mine.words).toContain("1 photo");

    const read = await step<Case>("support_reads_report", { parcel });
    expect(read.entries[0]?.body).toBe(words);
    const kept = Buffer.from(read.photos[0]?.content ?? "", "base64");
    expect(kept.subarray(0, 2).toString("hex")).toBe("ffd8");
    expect(Buffer.from(PHOTO, "base64").includes("Nokia Secret")).toBe(true);
    expect(kept.includes("Nokia Secret")).toBe(false);
    expect((await buyer.visit("myReport")).title).toBe("We are looking into it");

    await step("support_says", { case: read, step: "question", text: "Was the seal torn?" });
    expect((await buyer.visit("myReport")).words).toContain("Our question Was the seal torn?");
    const added = await buyer.visit("myReport", { do: "add", words: "Yes" });
    expect(added.words).toContain("We have it");
    const again = await step<Case>("support_reads_report", { parcel });
    await step("support_says", { case: again, step: "answer", text: "The seller sends another." });
    expect((await buyer.visit("myReport")).title).toBe("We have an answer for you");
    const objected = await buyer.visit("myReport", { do: "disagree" });
    expect(objected.words).toContain("A colleague who has not answered you yet reads it by");
    const seen = await step<Case>("seller_sees_report", { parcel });
    expect(seen.entries.map(({ body }) => body)).toEqual([words, "Yes", ""]);
    await buyer.visit("myReport", { do: "hideFromSeller" });
    expect((await step<Case>("seller_sees_report", { parcel })).entries).toEqual([]);
    expect((await buyer.visit("myReport", { do: "settle" })).title).toBe("This report is closed");
  });

  test("a payment that the seller does not answer is reported from the payment page", async () => {
    const { number } = await waiting();
    const buyer = browser();
    await buyer.open(number);
    const fields = { do: "sendPayment", trouble: "SELLER_IS_SILENT", mpesa: "tlt4 k7m9qx" };
    const sent = await buyer.visit("report", fields);
    expect(sent.title).toBe("We have your report");
    expect(sent.words).toContain("what kind of problem it is");
    expect((await buyer.visit("parcel")).html).toContain("/my-parcel/my-report");
  });
});

/** A network that loses one report: before the server has it, or on the way back. */
function losing(when: "before" | "after") {
  let held: (() => Promise<Response>) | null = null;
  const send: typeof fetch = async (input, init) => {
    if (held || !String(input).endsWith("/my-parcel/reports") || init?.method !== "POST") {
      return fetch(input, init);
    }
    const again: RequestInit = { ...init };
    delete again.signal;
    held = () => fetch(input, again);
    if (when === "after") await fetch(input, init);
    throw new TypeError("lost");
  };
  return { send, late: () => (held ? held() : Promise.reject(new Error("nothing was held"))) };
}
const hiddenIn = (html: string) =>
  Object.fromEntries(
    [...html.matchAll(/<input type="hidden" name="(\w+)" value="([^"]*)"/g)].map(
      ([, name = "", value = ""]) => [name, value],
    ),
  );

describe("an answer that is lost", () => {
  const asked = { do: "send", kind: "OTHER", words: "It smells of petrol." };
  const photo = () => new File([Buffer.from(PHOTO, "base64")], "box.jpg", { type: "image/jpeg" });

  test("after the report was stored: the page asks, and nothing is sent twice", async () => {
    const { parcel, number } = await waiting();
    const buyer = browser(losing("after").send);
    await buyer.open(number);
    const lost = await buyer.visit("report", asked, [photo()]);
    expect(lost.title).toBe("We do not know yet if this was saved");
    const checked = await buyer.visit("report", { ...hiddenIn(lost.html), do: "check" });
    expect(checked.title).toBe("We have your report");
    const { entries, photos } = await step<Case>("support_reads_report", { parcel });
    expect([entries.length, photos.length]).toEqual([1, 1]);
  });

  test("before it came there: the form comes back, and the old sending is refused for good", async () => {
    const { parcel, number } = await waiting();
    const { send, late } = losing("before");
    const buyer = browser(send);
    await buyer.open(number);
    const lost = await buyer.visit("report", asked, [photo()]);
    expect(lost.title).toBe("We do not know yet if this was saved");
    const back = await buyer.visit("report", { ...hiddenIn(lost.html), do: "check" });
    expect(back.title).toBe("Tell us more");
    expect(back.html).toContain("It smells of petrol.</textarea>");
    expect(back.words).toContain("Choose your photos again");
    expect((await late()).ok).toBe(false);
    const { key = "" } = hiddenIn(back.html);
    const sent = await buyer.visit("report", { ...asked, key }, [photo()]);
    expect(sent.title).toBe("We have your report");
    expect((await late()).ok).toBe(false);
    expect((await step<Case>("support_reads_report", { parcel })).entries).toHaveLength(1);
  });

  test("without photos the same press goes out again, and is one", async () => {
    const { parcel, number } = await waiting();
    const buyer = browser(losing("after").send);
    await buyer.open(number);
    const lost = await buyer.visit("report", asked);
    const again = await buyer.visit("report", { ...hiddenIn(lost.html), do: "send" });
    expect(again.title).toBe("We have your report");
    expect((await step<Case>("support_reads_report", { parcel })).entries).toHaveLength(1);
  });
});

interface Case {
  entries: { body: string }[];
  photos: { content: string }[];
}
