import type { Place, PlaceState } from "../../src/server/places";
import type { Person } from "../../src/server/session";
import { says } from "../../src/offline/testing/says";
import { answered } from "../../src/work/answer";
import type { ServerWork } from "../../src/work/ports";
import type { ParcelDetail, ShopPort } from "../../src/work/shopPorts";
import { type Ticket, writeTicket } from "../../src/work/ticket";
import { at, brian, sampleServer } from "./work";

export const SHOP: Place = {
  id: "shop-1",
  name: "Mama Njeri Shop",
  area: "Thika Section 9",
  address: "Next to the chemist",
  kind: "point",
};

export const MARY: Person = {
  id: "mary-1",
  name: "Mary Akoth",
  worksFor: SHOP.name,
  role: "SHOP",
  ending: "118",
};
export const ROSE: Person = { ...MARY, id: "rose-1", name: "Rose Akinyi", ending: "402" };
export const OTHER_MARY: Person = { ...MARY, id: "mary-2", ending: "907" };

export const KEVIN = { kind: "RIDER", id: "rider-1", name: "Kevin Otieno" } as const;

export const PLACE_STATE: PlaceState = {
  status: "active",
  space: { most: 60, used: 4, promised: 6, evidence: 1 },
  week: [0, 1, 2, 3, 4, 5].map(() => ({ opens: 480, closes: 1_200 })),
  special: [],
};

const detail = (parcelId: string, trackingNumber: string, person: string): ParcelDetail => ({
  parcelId,
  trackingNumber,
  person,
  personKey: person,
  contents: null,
  place: "HERE",
  shelf: null,
  lastDayMs: at(20) + 4 * 86_400_000,
  owes: null,
  saidPaidAtMs: null,
  isFeeDue: false,
  isKeptAsEvidence: false,
  isSealed: false,
  goesTo: null,
  named: null,
});

export const PETERS: ParcelDetail = {
  ...detail("p-peter", "4820552831074", "Peter Kiprono"),
  lastDayMs: at(20),
};

export const DETAILS: readonly ParcelDetail[] = [
  PETERS,
  { ...detail("p-brian", "4821664055237", "Brian Mutua"), owes: "KES 1,500" },
];

/** A server that can do what a shop needs. The app never sees it. */
export function sampleShopServer(nowMs: () => number, more: Partial<ShopPort> = {}): ServerWork {
  return {
    ...sampleServer(nowMs),
    shop: {
      parcels: async () => answered(DETAILS, nowMs()),
      leaving: async () =>
        answered(
          [
            {
              id: "leave-1",
              rider: { id: KEVIN.id, name: KEVIN.name },
              carrier: null,
              atMs: at(17),
              parcelIds: ["p-brian"],
            },
          ],
          nowMs(),
        ),
      shelve: async () => answered(true, nowMs()),
      found: async () => answered(true, nowMs()),
      payTo: async () => answered({ pay: brian.payToSeller, saidPaidAtMs: null }, nowMs()),
      notFound: async () => answered("7V3W CT43", nowMs()),
      problem: async () => answered("C7WT 34NP", nowMs()),
      notWanted: async () => answered(true, nowMs()),
      ...more,
    },
  };
}

export const DRESS = { parcelId: "p-dress", trackingNumber: "4821709364412" };
export const COMING = [
  DRESS,
  { parcelId: "p-cloth", trackingNumber: "4820331649520" },
  { parcelId: "p-shoes", trackingNumber: "4819883402760" },
];

export const squareOf = (ticket: Partial<Ticket> = {}) =>
  writeTicket({
    step: "GIVING",
    handoverId: "11111111-1111-4111-8111-111111111111",
    from: KEVIN,
    parcels: COMING,
    ...ticket,
  });

/** What the real server says about a place, for a phone that asks for it. */
export async function placeServer(address: string): Promise<Response> {
  const path = new URL(address).pathname;
  const item = { ...SHOP, status: "active" } as const;
  if (path === "/locations") return says("GET /locations", { items: [item], next_cursor: null });
  if (path === `/locations/${SHOP.id}`) return says("GET /locations/{locationId}", item);
  if (path.endsWith("/occupancy")) {
    const counts = { max_parcels: 60, occupied: 4, reserved: 6, evidence: 1 };
    return says("GET /locations/{locationId}/occupancy", { status: "active", ...counts });
  }
  if (path.endsWith("/opening-hours")) {
    const hours = { opens: "08:00", closes: "20:00" };
    const weekly = [0, 1, 2, 3, 4, 5].map((weekday) => ({ weekday, hours }));
    const schedule = { weekly, exceptions: [] };
    return says("GET /locations/{locationId}/opening-hours", { schedule });
  }
  return new Response("{}", { status: 404 });
}
