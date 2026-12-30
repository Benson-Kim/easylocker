// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import {
  button,
  field,
  lost,
  press,
  refused,
  setScreen,
  showPage,
  type,
} from "../../lib/testing/page";
import { organisationAdapter } from "./adapter";
import { Organisation } from "./Organisation";
import { OrganisationForm } from "./OrganisationForm";
import type { OrganisationDetails, OrganisationPort } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const details = (more: Partial<OrganisationDetails> = {}): OrganisationDetails => ({
  asOf: Date.now(),
  version: 3,
  stoppedBecause: null,
  documents: null,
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
const change = vi.fn<OrganisationPort["change"]>();
const newer = details({ version: 4, phone: "+254700000409", email: "shop@example.com" });
const port: OrganisationPort = { read, change, inClash: () => newer };
const open = (online = true) =>
  showPage(
    createElement(Organisation, {
      port,
      organisationId: "o1",
      online,
      till: createElement("p", null, "The till"),
    }),
  );

beforeEach(() => {
  read.mockReset().mockResolvedValue(details());
  change.mockReset().mockResolvedValue(details({ version: 4 }));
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
  expect(await screen.findByText("This organisation is closed")).toBeTruthy();
  expect(screen.queryByText(/You can book parcels/)).toBeNull();
  expect(screen.queryByRole("link", { name: "Edit details" })).toBeNull();
});

test("an error can be quoted and tried again, and an old page says so", async () => {
  read.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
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
    version: 2,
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

test("a suspended seller hears what stops, what goes on and why", async () => {
  read.mockResolvedValue(details({ status: "suspended", stoppedBecause: "the permit ended." }));
  open();
  const told = await screen.findByText(/Parcels already on the way still arrive/);
  expect(told.textContent).toContain("Reason: the permit ended.");
});

describe("editing the details", () => {
  const onDone = vi.fn();
  const edit = async () => {
    showPage(
      createElement(OrganisationForm, {
        port,
        organisationId: "o1",
        online: true,
        signInHref: "/sign-in",
        onDone,
      }),
    );
    await screen.findByLabelText("Phone number");
  };
  beforeEach(() => onDone.mockReset());

  test("sends only what changed, with the version it was read at", async () => {
    await edit();
    type("Address", "Moi Avenue, Nairobi ");
    await press(button("Save"));
    expect(change).toHaveBeenCalledTimes(1);
    expect(change.mock.calls[0]?.[0]).toEqual({
      organisationId: "o1",
      version: 3,
      address: "Moi Avenue, Nairobi",
    });
    expect(onDone).toHaveBeenCalledWith(true);
  });

  test("saving nothing new asks the server nothing", async () => {
    await edit();
    type("Phone number", "0700000401");
    await press(button("Save"));
    expect(change).not.toHaveBeenCalled();
    expect(onDone).toHaveBeenCalledWith(false);
  });

  test("a new phone number is typed twice, because messages about parcels go there", async () => {
    await edit();
    expect(screen.queryByLabelText("Phone number again")).toBeNull();
    type("Phone number", "0700 000 412");
    type("Phone number again", "0700 000 421");
    await press(button("Save"));
    expect(change).not.toHaveBeenCalled();
    expect(screen.getByText("The two phone numbers are not the same.")).toBeTruthy();
    expect(document.activeElement).toBe(field("Phone number again"));
    type("Phone number again", "+254700000412");
    await press(button("Save"));
    expect(change.mock.calls[0]?.[0]).toMatchObject({ phone: "0700 000 412" });
  });

  test("two presses save once", async () => {
    change.mockReturnValue(new Promise(() => undefined));
    await edit();
    type("Address", "Moi Avenue");
    const save = button("Save");
    await press(save);
    await press(save);
    expect(change).toHaveBeenCalledTimes(1);
  });

  test("after a lost answer the same change is asked about under the same key", async () => {
    change.mockRejectedValueOnce(lost());
    await edit();
    type("Address", "Moi Avenue");
    await press(button("Save"));
    expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
    expect(onDone).not.toHaveBeenCalled();
    for (const name of ["Address", "Phone number", /^Email/]) {
      expect(field(name).disabled).toBe(true);
    }
    await press(button("Check again"));
    const keys = change.mock.calls.map(([, key]) => key);
    expect(keys[0]).toBe(keys[1]);
    expect(onDone).toHaveBeenCalledWith(true);
  });

  const stale = () =>
    refused(409, "stale_version", {
      clash: { version: 4, values: {}, saved_at: "2026-12-24T11:09:00Z", saved_by: null },
    });

  test("somebody else's newer copy is shown beside what was typed, and nothing is lost", async () => {
    change.mockRejectedValueOnce(stale());
    await edit();
    type("Phone number", "0700 000 412");
    type("Phone number again", "0700 000 412");
    type("Address", "Moi Avenue");
    await press(button("Save"));
    expect(await screen.findByText(/saved them at 14:09/)).toBeTruthy();
    expect(screen.getByText("0700 000 412")).toBeTruthy();
    expect(screen.getByText("0700 000 409")).toBeTruthy();
    expect(screen.getByText("shop@example.com")).toBeTruthy();
    await press(button(/Reload and keep my choice/));
    expect(field("Address").value).toBe("Moi Avenue");
    expect(field("Email, if you have it").value).toBe("shop@example.com");
    await press(button("Save"));
    expect(change.mock.calls[1]?.[0]).toEqual({
      organisationId: "o1",
      version: 4,
      phone: "0700 000 412",
      address: "Moi Avenue",
    });
  });

  test("an old sign-in leads to a new one and keeps what was typed until then", async () => {
    change.mockRejectedValue(refused(403, "proof_needed"));
    await edit();
    type("Address", "Moi Avenue");
    await press(button("Save"));
    const way = await screen.findByRole("link", { name: "Sign in again" });
    expect(way.getAttribute("href")).toBe("/sign-in");
    expect(field("Address").value).toBe("Moi Avenue");
  });
});
