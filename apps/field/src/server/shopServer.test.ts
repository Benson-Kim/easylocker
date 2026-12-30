import type { CounterParcelItem } from "@easylocker/contracts";
import { expect, test, vi } from "vitest";

import { signerFrom } from "../offline/crypto";
import { FakeClock, InstantTimer } from "../offline/testing/fakes";
import { says } from "../offline/testing/says";
import { TestPhone } from "../offline/testing/phone";
import { ApiClient } from "./apiClient";
import { ShopServer } from "./shopServer";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));

const ITEM = {
  parcel_id: "p-1",
  tracking_number: "4820552831074",
  first_name: "Achieng",
  buyer_key: "p-1",
  contents: null,
  place: "HERE",
  shelf: "B2",
  last_day: "2027-01-02T14:00:00Z",
  is_evidence: false,
  is_sealed: false,
  pay_on_delivery: { amount: "12500.00", currency: "KES", said_paid_at: null },
  goes_to: null,
  leaves_with: null,
} as const;

async function shopWith(answer: (path: string, init: RequestInit) => Response) {
  const asked: string[] = [];
  const device = await TestPhone.paired();
  const key = await device.signingKeys.find();
  if (key === null) throw new Error("no key");
  const clock = new FakeClock();
  const api = new ApiClient({
    address: "https://server.invalid",
    fetch: async (url, init = {}) => {
      const { pathname, search } = new URL(String(url));
      asked.push(`${init.method} ${pathname}${search}`);
      return answer(`${pathname}${search}`, init);
    },
    timer: new InstantTimer(new Set([20_000])),
    token: async () => "t",
  });
  const signer = signerFrom(key);
  const shop = new ShopServer({ api, placeId: "shop-1", deviceId: "device-1", signer, clock });
  return { shop, asked };
}

const page = (items: readonly Partial<CounterParcelItem>[], next: string | null = null) =>
  says("GET /locations/{locationId}/parcels", {
    items,
    next_cursor: next,
    as_of: "2027-01-01T00:00:00Z",
  });

test("one list of two places answers what is here and who fetches it, page after page", async () => {
  const rider = { rider: { id: "r-1", first_name: "Kevin" }, carrier: "Fast" };
  const { shop, asked } = await shopWith((path) => {
    if (path.includes("EXPECTED")) return page([{ ...ITEM, parcel_id: "p-9", place: "EXPECTED" }]);
    if (path.includes("cursor=a%2Bb"))
      return page([{ ...ITEM, parcel_id: "p-2", leaves_with: rider }]);
    return page([{ ...ITEM, leaves_with: rider }], "a+b");
  });
  const [parcels, leaving] = await Promise.all([shop.parcels(), shop.leaving()]);

  expect(asked).toHaveLength(3);
  expect(parcels).toMatchObject({
    state: "OK",
    value: [
      { parcelId: "p-1", person: "Achieng", owes: "KES 12,500", shelf: "B2" },
      { parcelId: "p-2" },
      { parcelId: "p-9", place: "EXPECTED" },
    ],
  });
  expect(leaving).toMatchObject({
    value: [{ id: "r-1", rider: { name: "Kevin" }, atMs: null, parcelIds: ["p-1", "p-2"] }],
  });
});

test("a buyer's number that a server should ever send is not kept, not even its end", async () => {
  const told = { ...ITEM, recipient_phone: "+254712345678", phone_ending: "5678" };
  const { shop } = await shopWith((path) => page(path.includes("HERE") ? [told] : []));
  expect(JSON.stringify(await shop.parcels())).not.toMatch(/5678/);
});

test("an older server without these addresses is not available, and a missing parcel is refused", async () => {
  const problem = (message: string) =>
    Response.json({ error: { code: "not_found", message, reference: "A" } }, { status: 404 });
  const older = await shopWith(() => problem("Not Found"));
  expect(await older.shop.parcels()).toEqual({ state: "NOT_AVAILABLE" });
  expect(await older.shop.notFound("p-1", "k")).toEqual({ state: "NOT_AVAILABLE" });

  const newer = await shopWith(() => problem("This parcel is not at this place."));
  expect(await newer.shop.notFound("p-1", "k")).toMatchObject({ state: "REFUSED" });
});

test("a list that never ends is given up, and never shown as whole", async () => {
  const { shop } = await shopWith(() => page([ITEM], "again"));
  expect(await shop.parcels()).toMatchObject({ state: "FAILED" });
});

test("whom to pay is asked with the phone's own signature and without a session", async () => {
  const seen: RequestInit[] = [];
  const { shop } = await shopWith((_, init) => {
    seen.push(init);
    const payee = { kind: "TILL", number: "55501", registered_name: "Njeri Fabrics" } as const;
    return says("POST /pay-on-delivery/pay-to", { amount: "500.00", currency: "KES", payee });
  });
  expect(await shop.payTo("p-1")).toMatchObject({
    value: {
      pay: { amount: "KES 500", kind: "TILL", number: "55501", name: "Njeri Fabrics" },
      saidPaidAtMs: null,
    },
  });
  const headers = seen[0]?.headers as Record<string, string>;
  expect(headers["Device-Signature"]).toBeTruthy();
  expect(headers["Authorization"]).toBeUndefined();
});

test("what the buyer says is kept apart from what they still owe", async () => {
  const said = "2027-01-01T09:30:00Z";
  const owed = { amount: "500.00", currency: "KES", said_paid_at: said };
  const { shop } = await shopWith((path) =>
    path.includes("pay-to")
      ? says("POST /pay-on-delivery/pay-to", { payee: null, said_paid_at: said })
      : page(path.includes("HERE") ? [{ ...ITEM, pay_on_delivery: owed }] : []),
  );
  const saidPaidAtMs = Date.UTC(2027, 0, 1, 9, 30);
  expect(await shop.parcels()).toMatchObject({ value: [{ owes: "KES 500", saidPaidAtMs }] });
  expect(await shop.payTo("p-1")).toMatchObject({ value: { pay: null, saidPaidAtMs } });
});

test("nobody was named, somebody was, and a server that does not say are three answers", async () => {
  const collector = { name: "Mary Wanjiku", since: "2026-12-31T21:00:00Z" };
  const { shop } = await shopWith((path) =>
    path.includes("HERE")
      ? page([
          ITEM,
          { ...ITEM, parcel_id: "p-2", collector: null },
          { ...ITEM, parcel_id: "p-3", collector },
        ])
      : page([]),
  );
  const list = await shop.parcels();
  expect(list.state === "OK" && list.value.map(({ named }) => named)).toEqual([
    undefined,
    null,
    { name: "Mary Wanjiku", sinceMs: Date.UTC(2026, 11, 31, 21) },
  ]);
});
