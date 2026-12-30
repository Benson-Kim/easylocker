// @vitest-environment happy-dom
import { act, cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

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
import { emptyForm, newSeller, problemsIn, standingOf } from "./model";
import type { Registration, RegistrationPort } from "./port";
import { Register } from "./Register";
import { RegistrationStatus } from "./RegistrationStatus";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const TAX_NUMBER = "P000000000X";
const registration = (more: Partial<Registration> = {}): Registration => ({
  asOf: Date.now(),
  name: "Grace Njeri",
  phone: "+254712000111",
  legalType: "individual",
  status: "pending",
  documents: null,
  reason: null,
  ...more,
});
const port = {
  register: vi.fn<RegistrationPort["register"]>(),
  read: vi.fn<RegistrationPort["read"]>(),
};
const sendDocument = vi.fn<NonNullable<RegistrationPort["sendDocument"]>>();
const onRegistered = vi.fn();
const onLeave = vi.fn();
const openForm = (more: Partial<RegistrationPort> = {}, online = true) =>
  showPage(createElement(Register, { port: { ...port, ...more }, online, onRegistered, onLeave }));
const openStatus = (more: Partial<RegistrationPort> = {}, online = true) =>
  showPage(
    createElement(RegistrationStatus, {
      port: { ...port, ...more },
      organisationId: "o1",
      online,
    }),
  );

async function fillPerson() {
  await press(button("Next: your details"));
  type("Full name, as on your ID", "Grace Njeri");
  type("Phone number", "0712 000 111");
}
async function choose(label: string, name: string) {
  const input = document.querySelector(`input[aria-label="${label}: Choose a file"]`);
  if (!input) throw new Error(`No file input for ${label}`);
  const files = [new File(["x"], name, { type: "image/png" })];
  await act(async () => void fireEvent.change(input, { target: { files } }));
}

beforeEach(() => {
  vi.resetAllMocks();
  port.register.mockResolvedValue({ organisationId: "o1" });
  port.read.mockResolvedValue(registration());
  sendDocument.mockResolvedValue({});
  setScreen("phone");
});
afterEach(cleanup);

describe("what has to be filled in", () => {
  test("a business needs its tax number and address, a person does not", () => {
    const person = { ...emptyForm, name: "Grace", phone: "0712 000 111" };
    expect(problemsIn(person)).toEqual({});
    const business = { ...person, legalType: "business" as const };
    expect(Object.keys(problemsIn(business)).sort()).toEqual(["address", "taxNumber"]);
    const complete = { ...business, taxNumber: TAX_NUMBER, address: "River Road" };
    expect(problemsIn(complete)).toEqual({});
    expect(problemsIn({ ...person, taxNumber: "12" })).toHaveProperty("taxNumber");
  });

  test("what was left empty is sent as nothing", () => {
    expect(newSeller({ ...emptyForm, name: " Grace ", phone: "0712 000 111" })).toEqual({
      legalType: "individual",
      name: "Grace",
      phone: "0712 000 111",
      email: null,
      address: null,
      taxNumber: null,
    });
  });

  test("a rejected document matters more than waiting", () => {
    const rejected = { kind: "ID_BACK", review: "REJECTED", reason: null } as const;
    expect(standingOf(registration())).toBe("waiting");
    expect(standingOf(registration({ documents: [rejected] }))).toBe("documentRejected");
    expect(standingOf(registration({ status: "active" }))).toBe("approved");
    expect(standingOf(registration({ status: "something new" }))).toBe("closed");
  });
});

describe("registering", () => {
  test("asks for no documents while the server takes none, and registers once", async () => {
    openForm();
    expect(screen.getByText("Step 1 of 2")).toBeTruthy();
    await fillPerson();
    await press(button("Register"));
    expect(port.register).toHaveBeenCalledTimes(1);
    expect(onRegistered).toHaveBeenCalledWith("o1");
  });

  test("a phone may fill in the person's own details, and never the tax number", async () => {
    openForm();
    await press(button("Next: your details"));
    const hints = ["name", "phone", "email", "taxNumber"].map((name) =>
      document.querySelector(`input[name=${name}]`)?.getAttribute("autocomplete"),
    );
    expect(hints).toEqual(["name", "tel", "email", "off"]);
  });

  test("the phone's own Back goes one step back and keeps what was typed", async () => {
    openForm();
    await fillPerson();
    act(() => window.history.back());
    await press(await screen.findByRole("button", { name: "Next: your details" }));
    expect(field("Full name, as on your ID").value).toBe("Grace Njeri");
  });

  test("stops at what is missing", async () => {
    openForm();
    await press(screen.getByRole("radio", { name: /A business/ }));
    await press(button("Next: your details"));
    await press(button("Register"));
    expect(screen.getByText("Type the name.")).toBeTruthy();
    expect(screen.getByText("Type the address of the business.")).toBeTruthy();
    expect(document.activeElement).toBe(field("Legal name"));
    expect(port.register).not.toHaveBeenCalled();
  });

  test("without an answer it asks again with the same key", async () => {
    port.register.mockRejectedValueOnce(lost());
    openForm();
    await fillPerson();
    await press(button("Register"));
    expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
    for (const box of screen.getAllByRole<HTMLInputElement>("textbox")) {
      expect(box.disabled).toBe(true);
    }
    await press(button("Check again"));
    expect(port.register.mock.calls[1]).toEqual(port.register.mock.calls[0]);
    expect(onRegistered).toHaveBeenCalledTimes(1);
  });

  test.each([
    [refused(422, "invalid_tax_number"), /Type the KRA PIN as it is/],
    [refused(429, "too_many_requests"), /Too many changes at once/],
    [refused(422, "validation_failed", { reference: "E7K4MQ29" }), /E7K4.MQ29/],
    [refused(403, "staff_stay_outside"), /You work for us, so you cannot register a seller/],
  ])("%s keeps what was typed", async (error, words) => {
    port.register.mockRejectedValue(error);
    openForm();
    await fillPerson();
    await press(button("Register"));
    expect(await screen.findByText(words)).toBeTruthy();
    expect(field("Full name, as on your ID").value).toBe("Grace Njeri");
  });

  test("without a network nothing is sent, and the page says so", async () => {
    openForm({}, false);
    await fillPerson();
    expect(screen.getByText("Nothing has been sent yet.")).toBeTruthy();
    expect(button("Register")).toHaveProperty("disabled", true);
  });

  test("the way out is there until something was sent", async () => {
    openForm();
    await press(button("Back"));
    expect(onLeave).toHaveBeenCalledTimes(1);
  });
});

describe("documents, once the server takes them", () => {
  test("one that failed is sent again under its own key, and nothing else is repeated", async () => {
    sendDocument.mockResolvedValueOnce({}).mockRejectedValueOnce(lost());
    openForm({ sendDocument });
    expect(screen.getByText("Step 1 of 3")).toBeTruthy();
    await fillPerson();
    await press(button("Next: documents"));
    expect(button("Send for review")).toHaveProperty("disabled", true);
    await choose("National ID, front", "front.png");
    await choose("National ID, back", "back.png");
    await press(button("Send for review"));
    expect(await screen.findByText(/No answer came back. Trying again is safe/)).toBeTruthy();
    expect(onRegistered).not.toHaveBeenCalled();
    await press(button("Try again"));
    await waitFor(() => expect(onRegistered).toHaveBeenCalledWith("o1"));
    expect(port.register).toHaveBeenCalledTimes(1);
    const sent = sendDocument.mock.calls.map(([{ kind }, key]) => [kind, key]);
    expect(sent.map(([kind]) => kind)).toEqual(["ID_FRONT", "ID_BACK", "ID_BACK"]);
    expect(sent[2]).toEqual(sent[1]);
    expect(sent[1]?.[1]).not.toBe(sent[0]?.[1]);
  });

  test("only a rejected one is asked for again, with the reason", async () => {
    const documents = [
      { kind: "ID_FRONT", review: "ACCEPTED", reason: null },
      { kind: "ID_BACK", review: "REJECTED", reason: "Too dark to read." },
    ] as const;
    port.read.mockResolvedValue(registration({ documents }));
    openStatus({ sendDocument });
    expect(await screen.findByText("Too dark to read.")).toBeTruthy();
    expect(button("Send the new document")).toHaveProperty("disabled", true);
    await choose("National ID, back", "new.png");
    await waitFor(() => expect(button("Send the new document")).toHaveProperty("disabled", false));
    port.read.mockResolvedValue(registration());
    await press(button("Send the new document"));
    expect(sendDocument).toHaveBeenCalledTimes(1);
    expect(sendDocument.mock.calls[0]?.[0]).toMatchObject({
      organisationId: "o1",
      kind: "ID_BACK",
    });
    await waitFor(() => expect(port.read.mock.calls.length).toBeGreaterThan(2));
    await waitFor(() =>
      expect(document.activeElement?.textContent).toContain("We are checking your details"),
    );
  });
});

test("the notice opens beside the form, so nothing that was typed is lost, and only when it is open", async () => {
  const show = (privacyHref: string | null) =>
    showPage(
      createElement(Register, {
        port,
        online: true,
        onRegistered,
        onLeave: () => undefined,
        privacyHref,
      }),
    );
  show("/privacy");
  const link = await screen.findByRole("link", { name: /What we do with your information/ });
  expect(link.getAttribute("href")).toBe("/privacy");
  expect(link.getAttribute("target")).toBe("_blank");
  cleanup();
  show(null);
  expect(screen.queryByRole("link", { name: /your information/ })).toBeNull();
});

describe("how the registration stands", () => {
  test.each([
    ["pending", "We are checking your details"],
    ["active", "You can start sending parcels"],
    ["suspended", "Your account is suspended"],
    ["closed", "This registration is closed"],
  ])("%s", async (status, title) => {
    port.read.mockResolvedValue(registration({ status }));
    openStatus();
    expect(await screen.findByText(title)).toBeTruthy();
    const book = screen.queryByRole("link", { name: "Book a parcel" });
    expect(book !== null).toBe(status === "active");
  });

  test("says it is loading", () => {
    port.read.mockReturnValue(new Promise(() => undefined));
    openStatus();
    expect(screen.getByRole("status").textContent).toContain("Loading your registration");
  });

  test.each([
    [refused(403, "missing_permission"), "You cannot see this"],
    [refused(500, "internal_error"), "We could not load your registration"],
    [lost(), "We could not reach our system"],
  ])("%s is told apart from the others", async (error, title) => {
    port.read.mockRejectedValue(error);
    openStatus();
    expect(await screen.findByText(title)).toBeTruthy();
  });

  test("without a network, or when it is old, it says so", async () => {
    openStatus({}, false);
    expect(await screen.findByText(/how it stood when we last looked/)).toBeTruthy();
    cleanup();
    port.read.mockResolvedValue(registration({ asOf: Date.now() - 6 * 60 * 60_000 }));
    openStatus();
    expect(await screen.findByText(/This is 6 hours old/)).toBeTruthy();
  });
});
