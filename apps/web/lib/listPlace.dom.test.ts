// @vitest-environment happy-dom
import { act, cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { createElement, type ReactElement, useState } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { BackLink } from "../components/PageHeader";
import { noFilters } from "../features/parcels/model";
import { ParcelList } from "../features/parcels/ParcelList";
import type { ParcelListPort } from "../features/parcels/port";
import { createListPlaces, type ListPlaces, ListPlacesContext } from "./listPlace";
import { button, press, setScreen, showPage } from "./testing/page";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const load = vi.fn<ParcelListPort["load"]>(async (_, cursor) => ({
  asOf: Date.now(),
  nextCursor: cursor === null ? "second" : null,
  parcels: [
    {
      id: cursor ?? "first",
      trackingNumber: "4821709355128",
      recipientName: `On page ${cursor ?? "first"}`,
      destination: { kind: "door", place: null },
      status: "BOOKED",
      deliveryUnconfirmed: false,
      payOnDelivery: null,
      payOnDeliveryStatus: null,
      bookedAt: 0,
    },
  ],
}));

function List({ search = "" }: { search?: string }) {
  const [filters, onFilter] = useState({ ...noFilters, search });
  const options = { port: { load }, unsent: [], online: true, canBook: true, filters, onFilter };
  return createElement("main", null, createElement(ParcelList, options));
}

let places: ListPlaces;
let path = "";
/** The router draws the next page before the address bar says so. */
const go = (address: string) => {
  path = address.split("?")[0] ?? "";
  places.visit(path);
};
const show = (page: ReactElement = createElement(List)) =>
  showPage(createElement(ListPlacesContext, { value: { places, path }, children: page }));
const asked = () => load.mock.calls.at(-1)?.[1];
const openFromPageTwo = async () => {
  go("/parcels");
  show();
  window.history.replaceState(null, "", "/parcels?show=attention");
  await screen.findByText("On page first");
  await press(button("Next"));
  await screen.findByText("On page second");
  window.scrollTo(0, 640);
  fireEvent.click(screen.getByRole("link", { name: /On page second/ }));
  cleanup();
  window.history.replaceState(null, "", "/somewhere-else");
  window.scrollTo(0, 0);
};

beforeEach(() => {
  places = createListPlaces();
  load.mockClear();
  setScreen("phone");
});
afterEach(cleanup);

describe("a list that was left by opening a parcel", () => {
  test("is on the same page, at the same place, with the same row in hand", async () => {
    await openFromPageTwo();
    go("/parcels/second");
    go("/parcels/second/label");
    go("/parcels");
    show();
    const row = await screen.findByRole("link", { name: /On page second/ });
    expect(asked()).toBe("second");
    await waitFor(() => expect(document.activeElement).toBe(row));
    expect(window.scrollY).toBe(640);
    expect(screen.getByText("Page 2")).toBeTruthy();
    expect(button("Previous")).toHaveProperty("disabled", false);
  });

  test("is led back to with the group it showed", async () => {
    await openFromPageTwo();
    go("/parcels/second");
    show(createElement(BackLink, { href: "/parcels", label: "Parcels" }));
    expect(screen.getByRole("link").getAttribute("href")).toBe("/parcels?show=attention");
  });

  test("starts at its top when it is asked for something else", async () => {
    await openFromPageTwo();
    go("/parcels");
    show(createElement(List, { search: "Achieng" }));
    await screen.findByText("On page first");
    expect(asked()).toBeNull();
  });

  test("starts at its top after any other page, where a new booking is", async () => {
    await openFromPageTwo();
    go("/parcels/second");
    go("/book");
    go("/parcels");
    show();
    await screen.findByText("On page first");
    expect(asked()).toBeNull();
    await act(async () => undefined);
    expect(window.scrollY).toBe(0);
  });
});
