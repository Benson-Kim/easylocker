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
  "/api/parcels": { id: "p", tracking_number: "1", price: { total: "330.00", currency: "KES" } },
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
  await port.book(bookingRequest(doorForm, option, "address"), "booking-key");

  const sent = (path: string) => {
    const call = fetch.mock.calls.find(([url]) => url === path);
    return JSON.parse(String(call?.[1]?.body)) as unknown;
  };
  expect(sent("/api/addresses")).toMatchObject({ area: "Thika" });
  expect(sent("/api/parcels")).toMatchObject({
    quote_id: "quote-of-the-answer",
    option_id: "x".repeat(2_600),
  });
});
