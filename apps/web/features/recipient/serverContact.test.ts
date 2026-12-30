import { describe, expect, test, vi } from "vitest";

import { proxySettings } from "../../lib/bff/settings";
import { contacts } from "./serverContact";
import { createWords, senderNames } from "./words";

const settings = () =>
  proxySettings({ API_BASE_URL: "http://api.test/v1", WEB_ORIGIN: "https://example.test" });
const said = {
  as_of: "2025-12-31T11:05:00Z",
  support_phone: "0712 000 999",
  opens_hour: 8,
  closes_hour: 20,
  sender_names: ["EASYLOCKER", "EasyLockr"],
};
const MINUTE = 60_000;

describe("how to reach us", () => {
  test("is asked for once a minute, and no page waits for it twice", async () => {
    const send = vi.fn<typeof fetch>(async () => Response.json(said));
    const at = contacts({ fetch: send, settings });
    const first = await Promise.all([at(0), at(1), at(2)]);
    expect(first.map((one) => one.call?.dial)).toEqual(Array(3).fill("0712000999"));
    expect(String(send.mock.calls[0]?.[0])).toBe("http://api.test/v1/recipient/contact");
    await at(MINUTE - 1);
    expect(send).toHaveBeenCalledTimes(1);
    send.mockImplementation(() => new Promise(() => undefined));
    expect((await at(MINUTE)).call?.phone).toBe("0712 000 999");
    expect(send).toHaveBeenCalledTimes(2);
  });

  test.each([
    ["refuses", async () => new Response("no", { status: 503 })],
    ["is not there", () => Promise.reject(new Error("no network"))],
    ["says something else", async () => new Response("<html>")],
  ])("when the server %s the page offers no call", async (_, fails) => {
    const at = contacts({ fetch: vi.fn<typeof fetch>(fails), settings });
    const { call, senders } = await at(0);
    expect([call, senders]).toEqual([null, []]);
  });

  test("the last answer holds while the server is away", async () => {
    const send = vi.fn<typeof fetch>(async () => Response.json(said));
    const at = contacts({ fetch: send, settings });
    await at(0);
    send.mockRejectedValue(new Error("no network"));
    await at(MINUTE);
    expect((await at(MINUTE + 1)).call?.opens).toBe("08:00");
  });

  test("one name, two names and none make a sentence", async () => {
    const names = async (sender_names: string[]) => {
      const answers = async () => Response.json({ ...said, sender_names });
      const contact = await contacts({ fetch: vi.fn<typeof fetch>(answers), settings })(0);
      return senderNames(createWords("en", contact), "or");
    };
    expect(await names(["A"])).toBe("A");
    expect(await names(["A", "B"])).toBe("A or B");
    expect(await names([])).toBeNull();
  });
});
