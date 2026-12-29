import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { afterEach, describe, expect, test, vi } from "vitest";

import { GET, POST } from "../../app/my-parcel/[[...page]]/route";
import { areRecipientPagesOpen } from "../../lib/recipientAccess";
import { statusEntry } from "../../lib/status/registry";
import { addressOf, pageAt, RECIPIENT_PATH, stepIn } from "./address";
import { noContact, sampleContact } from "./contact";
import { shopAt } from "./hours";
import { messagesEn, type RecipientKey } from "./messages.en";
import { messagesSw } from "./messages.sw";
import { notBuiltPort } from "./notBuilt";
import { LARGEST_PHOTO_BYTES } from "./photos";
import {
  type Collection,
  type Parcel,
  RecipientFailure,
  type RecipientPort,
  type SellerPayment,
} from "./port";
import { respondWithSample } from "../demo/recipient/respond";
import { respond } from "./respond";
import { parcelLooks } from "./statusTag";
import { PAGE_IDS, type PageId } from "./view";
import { createWords, wordsIn } from "./words";

const at = (time: string) => Date.parse(`${time}:00+03:00`);
const NOW = at("2025-12-31T14:06");
const NUMBER = "4821709344156";

const parcel = (more: Partial<Parcel> = {}): Parcel => ({
  asOf: NOW,
  number: NUMBER,
  seller: "Njeri Fabrics",
  contents: "2 dresses",
  status: "AT_POINT",
  destination: {
    kind: "shop",
    shop: { name: "Mama Njeri Shop", area: "Section 9, Thika", landmark: null },
    days: [],
  },
  toPay: null,
  saidPaid: null,
  expectedOn: null,
  isLate: false,
  collectBy: at("2026-01-02T18:00"),
  acceptedAt: null,
  question: null,
  riderName: null,
  missed: null,
  shopSilentSince: null,
  isShopOut: false,
  isCodeLocked: false,
  refusal: null,
  hasReport: false,
  history: [],
  ...more,
});

const payment: SellerPayment = {
  asOf: NOW,
  seller: "Njeri Fabrics",
  at: "shop",
  amount: { minor: 150_000, currency: "KES" },
  when: "now",
  isNameWithheld: false,
  payTo: { kind: "till", number: "999999", endsIn: "99", name: null },
  status: "EXPECTED",
  claim: null,
  answeredAt: null,
  maySayPaid: true,
  lastDay: null,
  moneyBack: null,
};

const offer = {
  kind: "offer",
  shop: "Mama Njeri Shop",
  lastDay: at("2026-01-02T18:00"),
  newLastDay: at("2026-01-05T18:00"),
  timesLeft: 2,
  wasGiven: false,
  seen: "2026-01-02T15:00:00.123456Z",
} as const;

const as = (standing: "nobody" | "link" | "reader" | "owner", more: Partial<RecipientPort> = {}) =>
  ({ ...notBuiltPort, standing: () => Promise.resolve(standing), ...more }) as RecipientPort;

const ours = { "sec-fetch-site": "same-origin", host: "example.test" };

interface Sent {
  port?: RecipientPort;
  step?: string;
  fields?: Record<string, string | File>;
  headers?: Record<string, string>;
}

async function open(page: PageId, { port = notBuiltPort, step = "", fields, headers }: Sent = {}) {
  const url = `https://example.test${addressOf(RECIPIENT_PATH, page)}${step}`;
  let request = new Request(url, { headers: headers ?? {} });
  if (fields) {
    const hasFile = Object.values(fields).some((value) => value instanceof File);
    const body = new FormData();
    for (const [name, value] of Object.entries(fields)) body.append(name, value);
    const sent = hasFile ? body : new URLSearchParams(fields as Record<string, string>);
    const bytes = await new Response(sent).arrayBuffer();
    const type = new Response(sent).headers.get("content-type") ?? "";
    const boundary = new TextDecoder("latin1").decode(bytes.slice(0, 80)).split("\r\n")[0] ?? "";
    request = new Request(url, {
      method: "POST",
      body: bytes,
      headers: {
        "content-type": hasFile ? `multipart/form-data; boundary=${boundary.slice(2)}` : type,
        "content-length": String(bytes.byteLength),
        ...(headers ?? ours),
      },
    });
  }
  const answer = await respond(request, page, {
    port,
    now: NOW,
    href: (to, more) => addressOf(RECIPIENT_PATH, to, more),
    newKey: () => "new-key",
  });
  return { answer, html: await answer.text() };
}

const words = (html: string) =>
  html
    .replace(/<(style|script)[\s\S]*?<\/\1>/g, "")
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ");

const LOOKING = { do: "find", number: "4821 7093 44156", digits: "0000" };

afterEach(() => vi.unstubAllEnvs());

describe("the public address", () => {
  const visit = (method: "GET" | "POST", page: string[] = []) =>
    (method === "GET" ? GET : POST)(
      new Request(`https://example.test/my-parcel/${page.join("/")}`, { method }),
      { params: Promise.resolve({ page }) },
    );

  test("is closed, in every environment, until a deployment opens it", async () => {
    expect(areRecipientPagesOpen({})).toBe(false);
    expect(areRecipientPagesOpen({ NODE_ENV: "development" })).toBe(false);
    expect(areRecipientPagesOpen({ RECIPIENT_PAGES: "true" })).toBe(false);
    vi.stubEnv("RECIPIENT_PAGES", undefined);
    for (const method of ["GET", "POST"] as const) {
      const answer = await visit(method);
      expect(answer.status).toBe(404);
      expect(await answer.text()).toBe("Not found");
    }
  });

  test("needs no server until somebody looks for a parcel", async () => {
    vi.stubEnv("RECIPIENT_PAGES", "on");
    vi.stubEnv("API_BASE_URL", undefined);
    expect((await visit("GET")).status).toBe(200);
    expect((await visit("GET", ["is-this-sms-real"])).status).toBe(200);
    expect((await visit("GET", ["nowhere"])).status).toBe(404);
    expect((await visit("GET", ["parcel"])).headers.get("location")).toBe("/my-parcel");
    const { html } = await open("find", { fields: LOOKING });
    expect(words(html)).toContain("This page does not work yet");
  });

  test("every page has one address, and an address holds nothing it was not asked for", () => {
    for (const page of PAGE_IDS) {
      const segments = addressOf("/x", page).split("/").slice(2);
      expect(pageAt(segments)).toBe(page);
    }
    expect(stepIn(new URLSearchParams("step=<b>&shop=../x&about=NOPE&number=1"))).toEqual({});
  });
});

describe("finding a parcel", () => {
  test("a wrong pair is answered in one way, whatever was wrong with it", async () => {
    const findParcel = vi
      .fn<RecipientPort["findParcel"]>()
      .mockResolvedValue({ kind: "noMatch", triesLeft: 4 });
    const port = as("nobody", { findParcel });
    const one = await open("find", { port, fields: LOOKING });
    const other = await open("find", { port, fields: { ...LOOKING, number: "4821709690215" } });
    expect(one.answer.status).toBe(other.answer.status);
    expect(words(one.html)).toBe(words(other.html));
    expect(words(one.html)).toContain("We could not match these. Check the SMS.");
  });

  test("a mistyped number is caught before it costs a try", async () => {
    const findParcel = vi.fn<RecipientPort["findParcel"]>();
    const { html } = await open("find", {
      port: as("nobody", { findParcel }),
      fields: { ...LOOKING, number: "4821 7903 44156" },
    });
    expect(words(html)).toContain("One of these digits is not right");
    expect(html).toMatch(/<input[^>]*id="number"[^>]*autofocus/i);
    expect(html).toContain("<title>Problem: ");
    expect(findParcel).not.toHaveBeenCalled();
  });

  test("too many tries closes the form and says until when", async () => {
    const port = as("nobody", {
      findParcel: () => Promise.resolve({ kind: "locked", until: at("2025-12-31T14:35") }),
    });
    const { answer, html } = await open("find", { port, fields: LOOKING });
    expect(answer.status).toBe(429);
    expect(words(html)).toContain("Try again after 14:35");
    expect(html).not.toContain('name="digits"');
  });

  test("what was typed never gets into an address", async () => {
    const port = as("nobody", { findParcel: () => Promise.resolve({ kind: "matched" }) });
    const { answer } = await open("find", { port, fields: LOOKING });
    expect(answer.status).toBe(303);
    expect(answer.headers.get("location")).toBe("/my-parcel/parcel");
  });
});

describe("before someone has shown whose parcel it is", () => {
  const load = vi.fn<RecipientPort["parcel"]>(() => Promise.resolve(parcel()));

  test("a link on another phone shows that a parcel exists, and nothing else", async () => {
    const port = as("link", {
      parcel: load,
      glimpse: () => Promise.resolve({ asOf: NOW, progress: "waiting" }),
    });
    for (const page of PAGE_IDS.filter((id) => !["find", "link", "realSms"].includes(id))) {
      const { html } = await open(page, { port });
      expect(words(html), page).toContain("A parcel is waiting to be collected");
      expect(words(html), page).not.toMatch(/Njeri|dress|Thika|44156|KES/);
    }
    expect(load).not.toHaveBeenCalled();
  });

  test("a phone that only opened the link sees no till and changes nothing", async () => {
    const askForTime = vi.fn<RecipientPort["askForTime"]>();
    const sellerPayment = vi.fn<RecipientPort["sellerPayment"]>(() => Promise.resolve(payment));
    const port = as("reader", { askForTime, sellerPayment, moreTime: async () => offer });
    const till = await open("payment", { port });
    expect(words(till.html)).toContain("First, show us it is you");
    expect(till.html).not.toContain("999999");
    const time = await open("time", { port, fields: { do: "ask", key: "k" } });
    expect(words(time.html)).toContain("First, show us it is you");
    expect(askForTime).not.toHaveBeenCalled();
    expect(sellerPayment).not.toHaveBeenCalled();
  });

  test("a browser with nothing is sent to look for the parcel", async () => {
    const { answer } = await open("payment", { fields: { do: "ask", key: "k" } });
    expect(answer.headers.get("location")).toBe("/my-parcel");
  });
});

describe("a write", () => {
  const asked = { do: "ask", key: "the-key", seen: offer.seen };
  const writing = (askForTime: RecipientPort["askForTime"]) =>
    as("owner", { askForTime, moreTime: async () => offer });

  test("carries the key of the page, and leads back to the page", async () => {
    const askForTime = vi.fn<RecipientPort["askForTime"]>().mockResolvedValue("given");
    const { answer } = await open("time", { port: writing(askForTime), fields: asked });
    expect(askForTime).toHaveBeenCalledWith(offer.seen, "the-key");
    expect(answer.headers.get("location")).toBe("/my-parcel/more-time?step=given");
  });

  test.each(["failed", "noAnswer"] as const)(
    "that %s is sent again with the same key",
    async (kind) => {
      const port = writing(() => Promise.reject(new RecipientFailure(kind, "K7QM4XHD")));
      const { answer, html } = await open("time", { port, fields: asked });
      expect(answer.status).toBe(503);
      expect(html).toContain('name="key" value="the-key"');
      expect(html).toContain(`name="seen" value="${offer.seen}"`);
      expect(words(html)).toContain("K7QM 4XHD");
      expect(words(html).includes("We do not know yet if this was saved")).toBe(
        kind === "noAnswer",
      );
    },
  );

  test.each([
    ["another site", { "sec-fetch-site": "cross-site" }],
    ["a sister site", { "sec-fetch-site": "same-site" }],
    ["nowhere", {}],
    ["a hidden origin", { origin: "null", host: "example.test" }],
    ["another origin", { origin: "https://example.test.evil.test", host: "example.test" }],
    ["a page of another site", { referer: "https://evil.test/example.test", host: "example.test" }],
    [
      "a hidden origin with a page of ours",
      { origin: "null", referer: "https://example.test/a", host: "example.test" },
    ],
  ])("from %s is refused", async (_, headers) => {
    const askForTime = vi.fn<RecipientPort["askForTime"]>();
    const { answer } = await open("time", { port: writing(askForTime), fields: asked, headers });
    expect(answer.status).toBe(403);
    expect(askForTime).not.toHaveBeenCalled();
  });

  test.each([
    ["origin", { origin: "https://example.test" }],
    ["page", { referer: "https://example.test/my-parcel/more-time" }],
  ])("from an older browser counts when its %s is ours", async (_, from) => {
    const askForTime = vi.fn<RecipientPort["askForTime"]>().mockResolvedValue("given");
    const headers = { ...from, host: "example.test" };
    await open("time", { port: writing(askForTime), fields: asked, headers });
    expect(askForTime).toHaveBeenCalledOnce();
  });

  test("that is too large is not read", async () => {
    const { answer } = await open("someone", {
      port: as("owner"),
      fields: { do: "allow", name: "x".repeat(20_000) },
    });
    expect(answer.status).toBe(413);
  });
});

describe("a report", () => {
  const fields = { do: "send", key: "k", kind: "DAMAGED", words: "It is wet." };
  const reporting = async () => ({
    seller: "Njeri Fabrics",
    handedOver: null,
    open: null,
    daysSinceCollected: null,
  });

  test("with a photo that is too large keeps the words and is not sent", async () => {
    const sendReport = vi.fn<RecipientPort["sendReport"]>();
    const bytes = new Uint8Array(LARGEST_PHOTO_BYTES + 1);
    const photos = new File([bytes], "bag.jpg", { type: "image/jpeg" });
    const { html } = await open("report", {
      port: as("owner", { reporting, sendReport }),
      fields: { ...fields, photos },
    });
    expect(words(html)).toContain("bag.jpg was not added");
    expect(html).toContain("It is wet.</textarea>");
    expect(sendReport).not.toHaveBeenCalled();
  });

  test("goes out with its photo", async () => {
    const sendReport = vi.fn<RecipientPort["sendReport"]>().mockResolvedValue();
    const photos = new File(["x"], "bag.jpg", { type: "image/jpeg" });
    await open("report", {
      port: as("owner", { reporting, sendReport }),
      fields: { ...fields, photos },
    });
    const [report] = sendReport.mock.calls[0] ?? [];
    expect(report).toMatchObject({ kind: "DAMAGED", words: "It is wet." });
    expect(report?.photos.map(({ name }) => name)).toEqual(["bag.jpg"]);
  });
});

describe("a report with photos that did not get through", () => {
  const reporting = () =>
    Promise.resolve({ open: null, seller: "Njeri", handedOver: null, daysSinceCollected: null });
  const photo = () => new File(["x"], "bag.jpg", { type: "image/jpeg" });
  const sent = (photos = photo()) => ({
    do: "send",
    key: "first-key",
    kind: "DAMAGED",
    words: "It is wet.",
    photos,
  });
  const hidden = (html: string) => {
    const fields = html.matchAll(/<input type="hidden" name="(\w+)" value="([^"]*)"/g);
    return Object.fromEntries([...fields].map(([, name = "", value = ""]) => [name, value]));
  };
  const failing = (kind: "failed" | "noAnswer") =>
    vi
      .fn<RecipientPort["sendReport"]>()
      .mockRejectedValueOnce(new RecipientFailure(kind, "E7K4MQ29"))
      .mockResolvedValue();

  test("comes back as a form with its words, a new key, and a plain word about the photos", async () => {
    const sendReport = failing("failed");
    const port = as("owner", { reporting, sendReport });
    const { html, answer } = await open("report", { port, fields: sent() });
    expect(answer.status).toBe(200);
    expect(words(html)).toContain("We could not send your report");
    expect(words(html)).toContain("Choose your photos again");
    expect(words(html)).toContain("E7K4");
    expect(html).toContain("It is wet.</textarea>");
    expect(html).toContain('type="file"');
    expect(hidden(html).key).toBe("new-key");
  });

  test("whose answer was lost is asked about, and never sent again without its photos", async () => {
    const sendReport = failing("noAnswer");
    const whatBecameOf = vi.fn<RecipientPort["whatBecameOf"]>().mockResolvedValue("done");
    const port = as("owner", { reporting, sendReport, whatBecameOf });
    const lost = await open("report", { port, fields: sent() });
    expect(words(lost.html)).toContain("We do not know yet if this was saved");
    const again = { ...hidden(lost.html), do: "check" };
    expect(again).toMatchObject({ key: "first-key", words: "It is wet.", photosSent: "1" });
    expect(lost.html).toContain('value="check"');
    const { answer } = await open("report", { port, fields: again });
    expect(whatBecameOf).toHaveBeenCalledWith("first-key");
    expect(answer.headers.get("location")).toBe("/my-parcel/report?step=sent");
    expect(sendReport).toHaveBeenCalledTimes(1);
  });

  test("gets a new key only when the server will never take the first one", async () => {
    const sendReport = failing("noAnswer");
    const whatBecameOf = vi.fn<RecipientPort["whatBecameOf"]>().mockResolvedValue("never");
    const port = as("owner", { reporting, sendReport, whatBecameOf });
    const lost = await open("report", { port, fields: sent() });
    const { html } = await open("report", {
      port,
      fields: { ...hidden(lost.html), do: "check" },
    });
    expect(words(html)).toContain("Choose your photos again");
    expect(html).toContain("It is wet.</textarea>");
    expect(hidden(html)).toMatchObject({ key: "new-key", kind: "DAMAGED" });
    expect(hidden(html)).not.toHaveProperty("photosSent");
  });

  test("stays unknown, under its first key, while nobody can say", async () => {
    const whatBecameOf = vi
      .fn<RecipientPort["whatBecameOf"]>()
      .mockRejectedValue(new RecipientFailure("failed"));
    const port = as("owner", { reporting, sendReport: failing("noAnswer"), whatBecameOf });
    const lost = await open("report", { port, fields: sent() });
    const { html } = await open("report", {
      port,
      fields: { ...hidden(lost.html), do: "check" },
    });
    expect(words(html)).toContain("We do not know yet if this was saved");
    expect(hidden(html)).toMatchObject({ key: "first-key", photosSent: "1" });
  });

  describe("from a phone that has to give the digits first", () => {
    const proving = (sendReport = vi.fn<RecipientPort["sendReport"]>().mockResolvedValue()) => {
      let standing: "reader" | "owner" = "reader";
      const proveItIsMe = vi
        .fn<RecipientPort["proveItIsMe"]>()
        .mockResolvedValueOnce({ kind: "noMatch", triesLeft: 4 })
        .mockImplementation(async () => {
          standing = "owner";
          return { kind: "matched" };
        });
      const more = { reporting, sendReport, proveItIsMe, standing: async () => standing };
      return { port: as("reader", more), sendReport };
    };
    const plain = { do: "send", key: "first-key", kind: "DAMAGED", words: "It is wet." };

    test("is sent with its words and its key once they match, also after a wrong try", async () => {
      const { port, sendReport } = proving();
      const asked = await open("report", { port, fields: plain });
      expect(words(asked.html)).toContain("First, show us it is you");
      expect(sendReport).not.toHaveBeenCalled();
      const digits = { do: "goOn", digits: "0000" };
      const missed = await open("report", { port, fields: { ...hidden(asked.html), ...digits } });
      const { answer } = await open("report", {
        port,
        fields: { ...hidden(missed.html), ...digits },
      });
      expect(answer.headers.get("location")).toBe("/my-parcel/report?step=sent");
      expect(sendReport).toHaveBeenCalledTimes(1);
      expect(sendReport.mock.calls[0]).toMatchObject([{ words: "It is wet." }, "first-key"]);
    });

    test("comes back to have its photos chosen again, and is not sent without them", async () => {
      const { port, sendReport } = proving();
      const asked = await open("report", { port, fields: sent() });
      const digits = { do: "goOn", digits: "0000" };
      const missed = await open("report", { port, fields: { ...hidden(asked.html), ...digits } });
      const { html } = await open("report", {
        port,
        fields: { ...hidden(missed.html), ...digits },
      });
      expect(html).toContain("It is wet.</textarea>");
      expect(words(html)).toContain("Choose your photos again");
      expect(hidden(html)).toEqual({ key: "new-key", kind: "DAMAGED" });
      expect(sendReport).not.toHaveBeenCalled();
    });
  });

  test("without photos is sent again as it was", async () => {
    const sendReport = failing("noAnswer");
    const port = as("owner", { reporting, sendReport });
    const plain = { do: "send", key: "first-key", kind: "DAMAGED", words: "It is wet." };
    const lost = await open("report", { port, fields: plain });
    await open("report", { port, fields: { ...hidden(lost.html), do: "send" } });
    expect(sendReport.mock.calls[1]).toEqual(sendReport.mock.calls[0]);
  });

  test("says so too when only a field was wrong", async () => {
    const { html } = await open("report", {
      port: as("owner", { reporting, sendReport: vi.fn() }),
      fields: { ...sent(), words: " " },
    });
    expect(html).toContain('aria-invalid="true"');
    expect(words(html)).toContain("Choose your photos again");
  });
});

describe("the tracking page", () => {
  const show = async (more: Partial<Parcel>) =>
    (await open("parcel", { port: as("owner", { parcel: () => Promise.resolve(parcel(more)) }) }))
      .html;

  test("text from the server is text, never markup", async () => {
    const html = await show({ seller: '<img src=x onerror="alert(1)">', contents: "**bold**" });
    expect(html).not.toContain("<img");
    expect(html).toContain("&lt;img");
    expect(html).toContain("**bold**");
  });

  test("nobody is said to have ignored a call unless a call is on record", async () => {
    const missed = { at: NOW, reason: "NO_ANSWER" } as const;
    const way = { status: "IN_TRANSIT", collectBy: null } as const;
    const proven = await show({ ...way, missed: { ...missed, hasCallRecord: true } });
    const claimed = await show({ ...way, missed: { ...missed, hasCallRecord: false } });
    expect(words(proven)).toContain("Nobody answered our calls");
    expect(words(claimed)).not.toContain("Nobody answered our calls");
    expect(words(claimed)).toContain("The rider says nobody answered");
  });

  test("a status it does not know is unknown", async () => {
    const html = await show({ status: "TELEPORTED" as Parcel["status"], destination: null });
    expect(words(html)).toContain("We are checking where your parcel is");
  });

  test("the last day is a day in Kenya, not where the server is", async () => {
    const collectBy = at("2025-12-31T23:30");
    expect(words(await show({ collectBy }))).toContain("Today is the last day");
    expect(words(await show({ collectBy: at("2026-01-01T00:30") }))).not.toContain("last day");
  });
});

describe("a picture of the rider", () => {
  test.each([
    ["data:image/png;base64,AAAA", true],
    ["https://example.test/rider.png", false],
    ["data:image/svg+xml;base64,AAAA", false],
  ])("%s is shown: %s", async (photo, isShown) => {
    const { html } = await open("rider", {
      port: as("owner", {
        riderVisit: async () => ({
          kind: "coming",
          asOf: NOW,
          number: NUMBER,
          seller: "Kamau Phones",
          rider: {
            name: "Brian",
            photo,
            vehicle: "MOTORCYCLE",
            carrier: "Mwendo Carriers",
            lastArea: "Eldoret",
            lastSeenAt: NOW,
            phone: "0700 000 055",
          },
          address: { area: "Kapsoya", near: "Blue gate" },
          toPay: null,
          riderBefore: null,
          spot: null,
        }),
      }),
    });
    expect(html.includes("<img")).toBe(isShown);
  });
});

test("words that are too long come back whole, with how many are too many", async () => {
  const sendReport = vi.fn<RecipientPort["sendReport"]>();
  const reporting = () =>
    Promise.resolve({
      open: null,
      seller: "Njeri Fabrics",
      handedOver: null,
      daysSinceCollected: null,
    });
  const said = `${"torn ".repeat(200)}at the end`;
  const { html } = await open("report", {
    port: as("owner", { reporting, sendReport }),
    fields: { do: "send", key: "k", kind: "OTHER", words: said },
  });
  expect(sendReport).not.toHaveBeenCalled();
  expect(html).toContain(`${said}</textarea>`);
  expect(html).not.toContain("maxLength");
  expect(words(html)).toContain("Keep this to 1000 characters. It has 10 too many");
});

test.each([
  ["en", "It does not say that the goods are right."],
  ["sw", "Hausemi kwamba bidhaa ziko sawa."],
])("in %s the code is said to show a hand-over and no more", async (language, sentence) => {
  const headers = { cookie: `language=${language}` };
  const page = async (id: "parcel" | "code", state: string) => {
    const url = `https://example.test/demo/my-parcel${id === "code" ? "/code" : "/parcel"}?state=${state}`;
    return words(await (await respondWithSample(new Request(url, { headers }), id)).text());
  };
  expect(await page("parcel", "delivered")).toContain(sentence);
  expect(await page("code", "sent")).toContain(sentence);
});

describe("every answer", () => {
  test("is kept by no cache and listed by no search engine", async () => {
    const drawn = await open("find");
    const sent = await open("payment");
    for (const { answer } of [drawn, sent]) {
      expect(answer.headers.get("cache-control")).toBe("private, no-store");
      expect(answer.headers.get("x-robots-tag")).toContain("noindex");
    }
  });

  test("changes language without a script, and keeps the step", async () => {
    const { answer } = await open("realSms", { step: "?step=not-listed&language=sw" });
    expect(answer.headers.get("location")).toBe("/my-parcel/is-this-sms-real?step=not-listed");
    expect(answer.headers.get("set-cookie")).toContain("language=sw");
    const { html } = await open("find", { headers: { cookie: "language=sw" } });
    expect(html).toContain('<html lang="sw">');
  });
});

describe("the words", () => {
  const keys = Object.keys(messagesEn) as RecipientKey[];
  const marks = (text: string) => (text.match(/\{\w+\}|\*\*/g) ?? []).sort();

  test("both languages put the same things in the same messages", () => {
    for (const key of keys) expect(marks(messagesSw[key]), key).toEqual(marks(messagesEn[key]));
  });

  test("speak of a call only when there is a number", () => {
    const calls = /call us|on this page, never|\b(?:ku)?tupigi/i;
    const ofTheButton = ["shell.call", "shell.callWith", "callReference"];
    const labels = [...ofTheButton, "refuse.late.call", "place.arrived.call"];
    for (const language of ["en", "sw"] as const) {
      const [some, none] = [createWords(language), createWords(language, noContact)];
      const spoken = keys.filter((key) => !labels.includes(key));
      expect(spoken.filter((key) => calls.test(none.t(key)))).toEqual([]);
      expect(spoken.filter((key) => calls.test(some.t(key))).length).toBeGreaterThan(30);
      for (const key of spoken) expect(some.t(key) + none.t(key), key).not.toMatch(/[[\]|]/);
    }
  });

  test("speak of the menu once there is one, and of something that works until then", () => {
    for (const language of ["en", "sw"] as const) {
      for (const key of Object.keys(messagesEn) as RecipientKey[]) {
        if (!key.endsWith(".noMenu")) continue;
        const usual = key.replace(/\.noMenu$/, "") as RecipientKey;
        const said = (menu: string | null) =>
          createWords(language, { ...sampleContact, menu }).t(usual);
        expect(said(null)).not.toMatch(/\*\d*#|\{menu\}/);
        expect(said("*384#")).not.toBe(said(null));
      }
      expect(createWords(language, { ...sampleContact, menu: "*384#" }).t("locked.dial")).toContain(
        "*384#",
      );
    }
  });

  test("no page asks for money in our name or names this person as a recipient", () => {
    const all = [...Object.values(messagesEn), ...Object.values(messagesSw)];
    expect(all.filter((text) => /https?:|recipient|\bbuyer\b|mpokeaji/i.test(text))).toEqual([]);
  });

  test("times are said as people say them", () => {
    const [en, sw] = [wordsIn("en"), wordsIn("sw")];
    const evening = at("2026-01-02T18:00");
    expect(en.moment(evening)).toBe("Friday 2 January, 18:00");
    expect(sw.moment(evening)).toBe("Ijumaa 2 Januari, 18:00\u00a0jioni");
    expect(en.hour("08:00")).toBe("8:00");
    expect(["04:59", "05:00", "12:00", "16:00", "20:00"].map((time) => sw.hour(time))).toEqual([
      "4:59\u00a0usiku",
      "5:00\u00a0asubuhi",
      "12:00\u00a0mchana",
      "16:00\u00a0jioni",
      "20:00\u00a0usiku",
    ]);
  });
});

test("a shop is open from the minute it opens until the minute it closes", () => {
  const hours = [{ opens: "08:00", closes: "19:00" }];
  const days = [{ date: "2025-12-31", hours, isHoliday: false }];
  const isOpen = (time: string) => shopAt(days, at(`2025-12-31T${time}`)).isOpen;
  expect([isOpen("07:59"), isOpen("08:00"), isOpen("18:59"), isOpen("19:00")]).toEqual([
    false,
    true,
    true,
    false,
  ]);
});

describe("a shop that closes at midnight, after it, or never", () => {
  const span = (opens: string, closes: string) => ({ opens, closes });
  const days = (...hours: { opens: string; closes: string }[][]) =>
    hours.map((one, index) => ({ date: `2026-01-0${index + 1}`, hours: one, isHoliday: false }));
  const midnight = days([span("08:00", "00:00")], [span("08:00", "00:00")]);
  const night = [span("00:00", "02:00"), span("18:00", "00:00")];
  const late = days(night, night, night);
  const always = days([span("00:00", "00:00")], [span("00:00", "00:00")]);
  const pause = days([span("08:00", "13:00"), span("14:00", "18:00")]);

  test.each([
    ["until midnight, in the evening", midnight, "01T23:59", true, "02 00:00"],
    ["until midnight, right after it", midnight, "02T00:00", false, null],
    ["until midnight, before it opens", midnight, "02T07:59", false, null],
    ["until 2, in the evening", late, "01T22:00", true, "02 02:00"],
    ["until 2, after midnight", late, "02T01:59", true, "02 02:00"],
    ["until 2, once it has closed", late, "02T02:00", false, null],
    ["day and night, at noon", always, "01T12:00", true, null],
    ["day and night, at midnight", always, "02T00:00", true, null],
    ["with a pause, before it", pause, "01T12:59", true, "01 13:00"],
    ["with a pause, in it", pause, "01T13:30", false, null],
  ])("%s", (_, shop, time, isOpen, closes) => {
    const { isOpen: found, closesAt } = shopAt(shop, at(`2026-01-${time}`));
    expect(found).toBe(isOpen);
    expect(closesAt && `${closesAt.date.slice(-2)} ${closesAt.time}`).toBe(closes);
  });

  test("a night is one evening, told on the day it began", () => {
    expect(shopAt(late, at("2026-01-02T20:00")).today).toEqual([span("18:00", "02:00")]);
    expect(shopAt(late, at("2026-01-02T01:00")).today).toEqual([span("18:00", "02:00")]);
    expect(shopAt(pause, at("2026-01-01T13:30")).opensAt).toEqual({
      date: "2026-01-01",
      time: "14:00",
    });
  });

  test.each([
    ["en", midnight, "01T21:00", "Open now, until midnight."],
    ["sw", midnight, "01T21:00", "Pamefunguliwa sasa, hadi saa sita usiku."],
    ["en", late, "02T01:00", "Open now, until 2:00."],
    ["en", always, "01T12:00", "Open now, day and night."],
    ["en", late, "02T03:00", "Closed now. Opens today at 18:00"],
  ] as const)("in %s the page says it as people do: %#", async (language, shop, time, sentence) => {
    const collection: Collection = {
      asOf: NOW,
      shop: { name: "Night Shop", area: "Thika", landmark: null },
      days: shop,
      collectBy: at("2026-01-03T12:00"),
      daysLeft: null,
      isLaterForClosing: false,
      toPay: null,
      saidPaid: null,
      trouble: null,
      number: "4821709344156",
      seller: "Njeri Fabrics",
      isCodeLocked: false,
      mayLookInside: false,
      mayAskForTime: false,
      maySendSomeone: false,
    };
    const answer = await respond(
      new Request("https://example.test/my-parcel/collect", {
        headers: { cookie: `language=${language}` },
      }),
      "collect",
      {
        port: as("owner", { collection: () => Promise.resolve(collection) }),
        now: at(`2026-01-${time}`),
        href: (to, more) => addressOf(RECIPIENT_PATH, to, more),
        newKey: () => "k",
      },
    );
    expect(words(await answer.text()).replaceAll("\u00a0", " ")).toContain(sentence);
  });
});

test("a status looks the same here as in the rest of the product", () => {
  for (const [status, { tone }] of Object.entries(parcelLooks)) {
    expect(statusEntry("parcel", status).tone, status).toBe(tone);
  }
});

test("no script and no font is fetched, and no page stores anything in the browser", () => {
  const read = (file: string) =>
    readFileSync(fileURLToPath(new URL(`./${file}`, import.meta.url)), "utf8");
  expect(read("Document.tsx")).not.toMatch(/src=|rel="(?:stylesheet|preload)"/);
  expect(read("shrink.ts")).not.toMatch(/localStorage|sessionStorage|indexedDB|cookie|fetch\(/);
  expect(read("enhance.ts")).not.toMatch(/localStorage|sessionStorage|indexedDB|cookie|fetch\(/);
});

describe("a refusal somebody wrote down", () => {
  const written = (more: Partial<NonNullable<Parcel["refusal"]>> = {}) => ({
    at: at("2025-12-31T13:40"),
    kind: "told" as const,
    objectUntil: at("2025-12-31T14:40"),
    mayDeny: true,
    ...more,
  });
  const show = async (more: Partial<Parcel>, port: Partial<RecipientPort> = {}, fields?: object) =>
    open("parcel", {
      port: as("owner", { parcel: async () => parcel({ status: "EXPIRED", ...more }), ...port }),
      ...(fields ? { fields: fields as Record<string, string> } : {}),
    });

  test("can be denied, and until when is said", async () => {
    const denyRefusal = vi.fn(async () => undefined);
    const { html } = await show({ refusal: written() });
    expect(words(html)).toContain("Say so before 14:40");
    expect(html).toContain('value="deny"');
    const { answer } = await show(
      { refusal: written() },
      { denyRefusal },
      { do: "deny", key: "k1" },
    );
    expect(answer.status).toBe(303);
    expect(denyRefusal).toHaveBeenCalledExactlyOnceWith("k1");
  });

  test("no moment that is over is named", async () => {
    const { html } = await show({ refusal: written({ objectUntil: at("2025-12-31T14:00") }) });
    expect(words(html)).not.toContain("14:00");
    expect(words(html)).toContain("Your code still works until the parcel leaves");
  });

  test.each([
    ["denied", "You said that you did not refuse it. We are checking", "Being checked", false],
    ["doubt", "We are checking whether you refused this parcel", "Being checked", true],
    ["upheld", "We checked: this parcel was refused", "Refused", false],
    ["yours", "You refused this parcel", "Refused", false],
  ] as const)(
    "%s has a title and a badge that agree, and is denied only while that helps",
    async (kind, title, badge, mayBeDenied) => {
      const { html } = await show({ refusal: written({ kind, objectUntil: null }) });
      expect(words(html)).toContain(title);
      expect(words(html)).toContain(badge);
      expect(words(html)).not.toContain("Expired");
      expect(html.includes('value="deny"')).toBe(mayBeDenied);
    },
  );

  test("their own says that it cannot be undone once it left", async () => {
    const { html } = await show({ refusal: written({ kind: "yours", objectUntil: null }) });
    expect(words(html)).toContain("After that this cannot be undone");
  });

  test("on its way back the page still says why, and whom to call", async () => {
    const refusedAt = {
      kind: "REFUSED",
      at: at("2025-12-31T13:40"),
      town: null,
      place: null,
    } as const;
    const { html } = await show({
      status: "RETURNING",
      collectBy: null,
      history: [{ ...refusedAt, isBeingConfirmed: false }],
    });
    expect(words(html)).toContain("It was refused on");
    expect(html).toContain("tel:");
  });
});
