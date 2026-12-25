// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { organisationAdapter } from "./adapter";
import { Organisation } from "./Organisation";
import type { OrganisationDetails, OrganisationPort } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const details = (more: Partial<OrganisationDetails> = {}): OrganisationDetails => ({
  asOf: Date.now(),
  name: "Njeri Fabrics Limited",
  status: "active",
  legalType: "business",
  taxNumber: "00X",
  phone: "+254700000401",
  email: null,
  address: "River Road, Nairobi",
  ...more,
});
const read = vi.fn<OrganisationPort["read"]>();
const open = (online = true) =>
  showPage(
    createElement(Organisation, {
      port: { read },
      organisationId: "o1",
      online,
      till: createElement("p", null, "The till"),
    }),
  );

beforeEach(() => {
  read.mockReset().mockResolvedValue(details());
  setScreen("phone");
});
afterEach(cleanup);

test("shows the details and the till, with the phone written as everywhere else", async () => {
  open();
  expect(
    await screen.findByRole("heading", { level: 1, name: "Njeri Fabrics Limited" }),
  ).toBeTruthy();
  expect(screen.getByText("0700 000 401")).toBeTruthy();
  expect(screen.getByText("The till")).toBeTruthy();
  expect(screen.getByText(/You can book parcels/)).toBeTruthy();
  expect(screen.queryByText("Email")).toBeNull();
});

test("a standing this page does not know never reads as active", async () => {
  read.mockResolvedValue(details({ status: "constructor" }));
  open();
  expect(await screen.findByText("This organisation is closed.")).toBeTruthy();
});

test("an error can be quoted and tried again, and an old page says so", async () => {
  read.mockRejectedValue(refused(500, "internal", { reference: "E7K4MQ29" }));
  open();
  expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
  read.mockResolvedValue(details({ asOf: Date.now() - 3 * 60 * 60_000 }));
  await press(button("Try again"));
  expect(await screen.findByText(/This is 3 hours old/)).toBeTruthy();
  read.mockRejectedValue(lost());
  await press(button("Refresh"));
  expect(await screen.findByText("We could not refresh this page")).toBeTruthy();
});

test("the adapter asks for this organisation and passes on what the server masks", async () => {
  const organisation = vi.fn(async () => ({
    as_of: "2026-12-24T11:12:00Z",
    name: "Njeri",
    status: "pending",
    legal_type: "individual",
    tax_id_masked: "00X",
    phone: "+254700000401",
    email: null,
    address: null,
  }));
  const port = organisationAdapter({ organisation } as unknown as ApiClient);
  const { signal } = new AbortController();
  expect(await port.read("o1", signal)).toMatchObject({
    legalType: "individual",
    taxNumber: "00X",
  });
  expect(organisation).toHaveBeenCalledWith("o1", signal);
});
