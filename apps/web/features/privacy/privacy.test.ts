import { afterEach, describe, expect, test, vi } from "vitest";

import { GET as myParcel } from "../../app/my-parcel/[[...page]]/route";
import { GET } from "../../app/privacy/route";
import { calledBy } from "../label/model";
import { noticeWords } from "./words";

afterEach(() => vi.unstubAllEnvs());

const read = async (language = "en", query = "") => {
  const headers = { cookie: `language=${language}` };
  const answer = await GET(new Request(`https://example.test/privacy${query}`, { headers }));
  return { answer, html: await answer.text() };
};
const plain = (html: string) =>
  html.replace(/<(style|script)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, " ");
const said = (language: "en" | "sw") => JSON.stringify(noticeWords[language]);

describe("the notice about people's information", () => {
  test.each([undefined, "", "on", "yes"])("is closed while the setting is %s", async (setting) => {
    if (setting !== undefined) vi.stubEnv("PRIVACY_NOTICE", setting);
    expect((await read()).answer.status).toBe(404);
  });

  test.each([
    ["en", "This is a draft", "A lawyer has not approved it yet"],
    ["sw", "Hii ni rasimu", "Mwanasheria bado hajaiidhinisha"],
  ])("opened, it says in %s that it is a draft", async (language, title, body) => {
    vi.stubEnv("PRIVACY_NOTICE", "draft");
    const { answer, html } = await read(language);
    expect(answer.status).toBe(200);
    expect(answer.headers.get("cache-control")).toBe("private, no-store");
    expect(html).toContain(`<html lang="${language}">`);
    expect(plain(html)).toContain(title);
    expect(plain(html)).toContain(body);
    expect(html).not.toContain("<script");
  });

  test("changes language without a script", async () => {
    vi.stubEnv("PRIVACY_NOTICE", "draft");
    const { answer } = await read("en", "?language=sw");
    expect(answer.headers.get("location")).toBe("/privacy");
    expect(answer.headers.get("set-cookie")).toContain("language=sw");
  });

  test("has no gap that somebody forgot to fill in, and both languages say as much", () => {
    for (const language of ["en", "sw"] as const) expect(said(language)).not.toMatch(/[[{<]\w/);
    const shape = (language: "en" | "sw") =>
      noticeWords[language].parts.map(({ says }) => says.length);
    expect(shape("sw")).toEqual(shape("en"));
    expect(noticeWords.sw.draft.missing).toHaveLength(noticeWords.en.draft.missing.length);
  });

  test("promises no time, no place and no number that nobody has decided", () => {
    for (const language of ["en", "sw"] as const) {
      expect(said(language)).not.toMatch(/\d/);
      expect(said(language)).not.toMatch(/0700|\+254|\*000/);
    }
  });

  test("what it says of the label is what the label does", () => {
    expect(said("en")).toContain(
      "The label shows only what people call you and where the parcel goes. Your phone number is not on it.",
    );
    expect(calledBy("Achieng Odhiambo")).toBe("Achieng");
  });
});

describe("the way to it from the pages about a parcel", () => {
  const visit = async () => {
    vi.stubEnv("RECIPIENT_PAGES", "on");
    const answer = await myParcel(new Request("https://example.test/my-parcel"), {
      params: Promise.resolve({}),
    });
    return answer.text();
  };

  test("is there once it is open", async () => {
    vi.stubEnv("PRIVACY_NOTICE", "draft");
    expect(await visit()).toContain('href="/privacy"');
  });

  test("leads nowhere before", async () => {
    expect(await visit()).not.toContain("/privacy");
  });
});
