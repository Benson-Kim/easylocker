import { describe, expect, test, vi } from "vitest";

import { GET, POST } from "../../../app/demo/my-parcel/[[...page]]/route";
import { addressOf } from "../../recipient/address";
import { noContact } from "../../recipient/contact";
import { PAGE_IDS } from "../../recipient/view";
import { respondWithSample } from "./respond";
import { samples } from "./samples";
import { RECIPIENT_DEMO_PATH, stateNames } from "./states";

const every = PAGE_IDS.flatMap((page) => stateNames(page).map((state) => ({ page, state })));

function visit(path: string, init?: RequestInit) {
  const [address = ""] = path.split("?");
  const page = address.slice(RECIPIENT_DEMO_PATH.length).split("/").filter(Boolean);
  const answer = init?.method === "POST" ? POST : GET;
  return answer(new Request(`http://localhost${path}`, init), {
    params: Promise.resolve({ page }),
  });
}

/** Ours, and the number of one made-up delivery. */
const KNOWN_PHONES = /0700 000 0(?:00|55)|\+2547000000(?:00|55)|0700000055/g;

test("the list of states and the samples name the same ones", () => {
  for (const page of PAGE_IDS) {
    expect(Object.keys(samples[page]).sort()).toEqual([...stateNames(page)].sort());
  }
});

describe.each(["en", "sw"])("in %s", (language) => {
  test.each(every)("$page: $state", async ({ page, state }) => {
    const path = `${addressOf(RECIPIENT_DEMO_PATH, page)}?state=${state}`;
    const answer = await visit(path, { headers: { cookie: `language=${language}` } });
    const html = await answer.text();
    const text = html
      .replace(/<(style|script)[\s\S]*?<\/\1>/g, "")
      .replace(/<[^>]+>/g, " ")
      .replaceAll("\u00a0", " ");
    expect(answer.status).toBe(200);
    expect(html).toContain(`<html lang="${language}">`);
    expect(html.match(/<h1/g)).toHaveLength(1);
    expect(text).not.toMatch(/\*\*|undefined|NaN|Invalid|\[object/);
    // Only what the script fills in may still have a gap, and it stays hidden until then.
    expect(text.replace(/\{(?:name|metres)\}/g, "")).not.toMatch(/\{\w+\}/);
    // There is no menu to dial yet, so no page may send anybody there.
    expect(text).not.toMatch(/\*\d+#|\bdial\b|\bmenu\b|\bmenyu\b|bonyeze/i);
    expect(text.replace(KNOWN_PHONES, "")).not.toMatch(/\b0[17]\d{2} ?\d{3} ?\d{3}\b/);
    expect(html).not.toMatch(/(?:href|action|src)="https?:/);
  });
});

describe.each(["en", "sw"])("in %s, while we have no number to call,", (language) => {
  test.each(every)("$page: $state sends nobody to the phone", async ({ page, state }) => {
    const request = new Request(`http://localhost/?state=${state}`, {
      headers: { cookie: `language=${language}` },
    });
    const html = await (await respondWithSample(request, page, noContact)).text();
    expect(html).not.toMatch(/call us|call you from|\b(?:ku)?tupigi|0700 000 000|254700000000/i);
    if (state !== "loading") expect(html).not.toMatch(/<p>\s*<\/p>/);
  });
});

test("every link of every state leads to a page that is there", async () => {
  const links = new Set<string>();
  for (const { page, state } of every) {
    const html = await (
      await visit(`${addressOf(RECIPIENT_DEMO_PATH, page)}?state=${state}`)
    ).text();
    for (const [, href = ""] of html.matchAll(/href="(\/[^"]*)"/g)) {
      links.add(href.replaceAll("&amp;", "&"));
    }
  }
  expect(links.size).toBeGreaterThan(40);
  for (const link of links) expect((await visit(link)).status, link).toBe(200);
});

test("only a page with a photo field brings along what makes photos smaller", async () => {
  for (const { page, state } of every) {
    const html = await (
      await visit(`${addressOf(RECIPIENT_DEMO_PATH, page)}?state=${state}`)
    ).text();
    expect(html.includes("toBlob"), `${page} ${state}`).toBe(html.includes('type="file"'));
  }
});

test("a press leads to the state that follows it", async () => {
  const press = async (path: string, fields: Record<string, string>) => {
    const body = new URLSearchParams(fields).toString();
    const answer = await visit(path, {
      method: "POST",
      body,
      headers: {
        "content-type": "application/x-www-form-urlencoded",
        "content-length": String(body.length),
        "sec-fetch-site": "same-origin",
      },
    });
    return answer.headers.get("location");
  };
  expect(await press("/demo/my-parcel/code?state=ready", { do: "send" })).toBe(
    "/demo/my-parcel/code?state=sent",
  );
  expect(await press("/demo/my-parcel/not-delivered?state=refused", { do: "refused" })).toBe(
    "/demo/my-parcel/not-delivered?state=goesBack",
  );
});

test("is closed in production unless asked for", async () => {
  vi.stubEnv("NODE_ENV", "production");
  expect((await visit("/demo/my-parcel?state=ready")).status).toBe(404);
  vi.unstubAllEnvs();
});
