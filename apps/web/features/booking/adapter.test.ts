import { expect, test, vi } from "vitest";

import { createApiClient } from "../../lib/api/client";
import { bookingAdapter } from "./adapter";
import { bookingRequest } from "./model";
import { doorForm } from "./testing";

const kes = (amount: string) => ({ amount, currency: "KES" });
const answers: Record<string, object> = {
  "/api/quotes": {
    as_of: "2026-12-25T00:00:00Z",
    quote_id: "quote-of-the-answer",
    options: [
      {
        id: "x".repeat(2_600),
        service: "next_day",
        total: kes("330.00"),
        lines: [{ kind: "platform_fee", amount: kes("330.00") }],
        expires_at: "2026-12-25T00:15:00Z",
      },
    ],
    missing: [],
  },
  "/api/session": { active_organisation_id: "seller" },
  "/api/addresses": { id: "address" },
  "/api/collection-address": { version: 4 },
  "/api/parcels": {
    id: "p",
    tracking_number: "1",
    price: { total: "330.00", currency: "KES" },
    contents_check_required: true,
  },
};

test("a booking names the quote, the whole option id and an address in the quoted area", async () => {
  const fetch = vi.fn<typeof globalThis.fetch>(async (url) =>
    Response.json(answers[String(url).split("?")[0] ?? ""]),
  );
  const clock = () => 0;
  const port = bookingAdapter(createApiClient({ fetch, clock }), "seller", clock);
  const size = { lengthMm: 300, widthMm: 200, heightMm: 100, weightG: 2_000 };
  const quote = await port.quote(
    { fromArea: "Westlands", to: { area: "Thika" }, size },
    new AbortController().signal,
  );
  const [option] = quote.options;
  if (!option) throw new Error("no option");
  await port.enterAddress({ area: "Thika", text: "House 9", landmark: null }, "address-key");
  await port.book(
    bookingRequest(doorForm, option, "address", { payOnDelivery: true }),
    "booking-key",
  );

  const sent = (path: string) => {
    const call = fetch.mock.calls.find(([url]) => url === path);
    return JSON.parse(String(call?.[1]?.body)) as unknown;
  };
  expect(sent("/api/addresses")).toMatchObject({ area: "Thika" });
  expect(sent("/api/parcels")).toMatchObject({
    quote_id: "quote-of-the-answer",
    option_id: "x".repeat(2_600),
    declared_value: "3000",
    refused_goods: { list_version: 1, contains: [] },
    drop_off_location_id: null,
  });
});

const portWith = (fetch: typeof globalThis.fetch) =>
  bookingAdapter(createApiClient({ fetch, clock: () => 0 }), "seller", () => 0);

test("no collection address yet is an answer, any other failure is not", async () => {
  const answer = (status: number, code: string) =>
    portWith(async () =>
      Response.json(
        { error: { code, message: code, reference: "E7K4MQ29", fields: [] } },
        { status },
      ),
    ).collectionAddress(new AbortController().signal);
  expect(await answer(404, "not_found")).toBeNull();
  await expect(answer(404, "not_forwarded")).rejects.toThrow();
  await expect(answer(500, "internal")).rejects.toThrow();
});

test("setting the collection address enters it first, each write under its own key", async () => {
  const fetch = vi.fn<typeof globalThis.fetch>(async (url) => Response.json(answers[String(url)]));
  const input = { version: 3, area: "Thika", text: "Shop 4", landmark: null };
  await portWith(fetch).setCollectionAddress(input, "intent-key-0001");
  const sent = fetch.mock.calls.map(([url, init]) => [
    url,
    new Headers(init?.headers).get("Idempotency-Key"),
    JSON.parse(String(init?.body)) as unknown,
  ]);
  expect(sent).toEqual([
    [
      "/api/addresses",
      "intent-key-0001-address",
      { area: "Thika", text: "Shop 4", landmark: null },
    ],
    ["/api/collection-address", "intent-key-0001", { version: 3, address_id: "address" }],
  ]);
});
