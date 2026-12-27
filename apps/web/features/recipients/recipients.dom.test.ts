// @vitest-environment happy-dom
import { cleanup, screen, waitFor, within } from "@testing-library/react";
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
import { recipientsAdapter } from "./adapter";
import type { RecipientPage, RecipientsPort, SavedRecipient } from "./port";
import { RecipientForm } from "./RecipientForm";
import { RecipientList } from "./RecipientList";
import type { RecipientListOptions } from "./useRecipientList";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const saved: SavedRecipient = {
  id: "r1",
  version: 3,
  name: "Achieng Odhiambo",
  phone: "+254712000111",
  email: null,
  address: { area: "Thika", text: "House 4", landmark: null },
};
const page = (more: Partial<RecipientPage> = {}): RecipientPage => ({
  asOf: Date.now(),
  recipients: [saved],
  nextCursor: null,
  ...more,
});

const port = {
  list: vi.fn<RecipientsPort["list"]>(),
  read: vi.fn<RecipientsPort["read"]>(),
  areas: vi.fn<RecipientsPort["areas"]>(),
  save: vi.fn<RecipientsPort["save"]>(),
  change: vi.fn<RecipientsPort["change"]>(),
};
const remove = vi.fn<NonNullable<RecipientsPort["remove"]>>();
const onDone = vi.fn();
const onOpen = vi.fn();

const openList = (options: Partial<RecipientListOptions> = {}) =>
  showPage(
    createElement(RecipientList, {
      port,
      online: true,
      canManage: true,
      canBook: true,
      ...options,
    }),
  );
const openForm = (recipientId: string | null, more: Partial<RecipientsPort> = {}, online = true) =>
  showPage(
    createElement(RecipientForm, {
      port: { ...port, ...more },
      recipientId,
      online,
      onDone,
      onOpen,
      onCancel: vi.fn(),
    }),
  );

beforeEach(() => {
  vi.resetAllMocks();
  port.list.mockResolvedValue(page());
  port.read.mockResolvedValue(saved);
  port.areas.mockResolvedValue(["Thika", "Nakuru"]);
  port.save.mockResolvedValue(saved);
  port.change.mockResolvedValue(saved);
  remove.mockResolvedValue({});
  setScreen("phone");
});
afterEach(cleanup);

describe("the list", () => {
  test.each(["phone", "wide"] as const)("shows each recipient on a %s screen", async (size) => {
    setScreen(size);
    openList();
    expect(await screen.findByText("Achieng Odhiambo")).toBeTruthy();
    expect(screen.getByText("Thika, House 4")).toBeTruthy();
    const send = screen.getByRole("link", { name: "Send a parcel to Achieng Odhiambo" });
    expect(send.getAttribute("href")).toBe("/book?to=r1");
    const edit = screen.getByRole("link", { name: "Edit Achieng Odhiambo" });
    expect(edit.getAttribute("href")).toBe("/recipients/r1");
    expect(screen.getByText(/^As of/)).toBeTruthy();
  });

  test("says it is loading", () => {
    port.list.mockReturnValue(new Promise(() => undefined));
    openList();
    expect(screen.getByRole("status").textContent).toContain("Loading saved recipients");
  });

  test("an empty list invites the first one", async () => {
    port.list.mockResolvedValue(page({ recipients: [] }));
    openList();
    expect(await screen.findByRole("heading", { name: "No saved recipients yet" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Add a recipient" })).toBeTruthy();
  });

  test("a search goes to the server, and nothing found is not an empty list", async () => {
    openList();
    await screen.findByText("Achieng Odhiambo");
    port.list.mockResolvedValue(page({ recipients: [] }));
    type("Find a recipient", " Wanjala ");
    await press(button("Find"));
    expect(port.list.mock.calls.at(-1)?.slice(0, 2)).toEqual(["Wanjala", null]);
    expect(
      await screen.findByRole("heading", { name: "No recipient matches “Wanjala”" }),
    ).toBeTruthy();
    port.list.mockResolvedValue(page());
    await press(button("Show all recipients"));
    expect(document.activeElement).toBe(field("Find a recipient"));
    expect(await screen.findByText("Achieng Odhiambo")).toBeTruthy();
  });

  test.each([
    [{ kind: "saved", name: "Achieng" } as const, "Achieng is saved"],
    [{ kind: "deleted" } as const, "The recipient is deleted"],
  ])("says once what was done on the page before: %j", async (done, title) => {
    openList({ done });
    const words = await screen.findByText(title);
    expect(document.activeElement?.contains(words)).toBe(true);
  });

  test("an error can be quoted and tried again", async () => {
    port.list.mockRejectedValue(refused(500, "internal", { reference: "E7K4MQ29" }));
    openList();
    expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
    port.list.mockResolvedValue(page());
    await press(button("Try again"));
    expect(await screen.findByText("Achieng Odhiambo")).toBeTruthy();
  });

  test("no permission names the role that gives it", async () => {
    port.list.mockRejectedValue(
      refused(403, "missing_permission", { givenByRole: "seller_admin" }),
    );
    openList();
    expect(await screen.findByText(/It comes with the role Seller administrator/)).toBeTruthy();
  });

  test("someone who may only read gets no controls to change", async () => {
    openList({ canManage: false, canBook: false });
    await screen.findByText("Achieng Odhiambo");
    expect(screen.queryByRole("link")).toBeNull();
  });

  test("without a network the list stays, and only sending is offered", async () => {
    openList({ online: false });
    await screen.findByText("Achieng Odhiambo");
    expect(screen.getByText(/Adding, editing and searching need a network/)).toBeTruthy();
    expect(button("Add a recipient")).toHaveProperty("disabled", true);
    expect(screen.queryByRole("link", { name: /^Edit/ })).toBeNull();
    expect(screen.getByRole("link", { name: /^Send a parcel/ })).toBeTruthy();
  });

  test("an old list says so and can be refreshed", async () => {
    port.list.mockResolvedValue(page({ asOf: Date.now() - 6 * 60 * 60_000 }));
    openList();
    expect(await screen.findByText(/This is 6 hours old/)).toBeTruthy();
    port.list.mockRejectedValue(lost());
    await press(button("Refresh"));
    expect(await screen.findByText("We could not refresh this list")).toBeTruthy();
  });

  test("pages follow the cursors", async () => {
    port.list.mockResolvedValue(page({ nextCursor: "c2" }));
    openList();
    await screen.findByText("Achieng Odhiambo");
    await press(button("Next"));
    expect(port.list.mock.calls.at(-1)?.[1]).toBe("c2");
    await press(button("Previous"));
    expect(port.list.mock.calls.at(-1)?.[1]).toBeNull();
  });
});

function fillNew() {
  type("Name", "Brian Mutua");
  type("Phone number", "0712 000 222");
  type("Phone number again", "0712 000 222");
}

describe("adding and editing", () => {
  test("a new recipient is saved once and leads back", async () => {
    openForm(null);
    await press(button("Save"));
    expect(screen.getByText("Type the recipient’s name.")).toBeTruthy();
    expect(port.save).not.toHaveBeenCalled();
    fillNew();
    await press(button("Save"));
    expect(port.save).toHaveBeenCalledWith(
      {
        name: "Brian Mutua",
        phone: { number: "0712 000 222", again: "0712 000 222" },
        email: null,
        address: null,
      },
      expect.any(String),
    );
    expect(onDone).toHaveBeenCalledTimes(1);
  });

  test("without an answer it asks again with the same key", async () => {
    port.save.mockRejectedValueOnce(lost());
    openForm(null);
    fillNew();
    await press(button("Save"));
    expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
    expect(onDone).not.toHaveBeenCalled();
    for (const name of ["Name", "Phone number"]) expect(field(name).disabled).toBe(true);
    await press(button("Check again"));
    expect(port.save.mock.calls[1]).toEqual(port.save.mock.calls[0]);
    expect(onDone).toHaveBeenCalledTimes(1);
  });

  test("a number that is already saved leads to the one who has it", async () => {
    port.save.mockRejectedValue(refused(409, "recipient_already_saved"));
    openForm(null);
    fillNew();
    await press(button("Save"));
    expect(await screen.findByText("This number is already saved for someone.")).toBeTruthy();
    await press(button("Open the saved one"));
    expect(port.list.mock.calls.at(-1)?.[0]).toBe("0712 000 222");
    await waitFor(() => expect(onOpen).toHaveBeenCalledWith("r1"));
  });

  test.each([
    ["the server is unwell", () => Promise.reject(lost()), /could not load your saved recipients/],
    [
      "nobody is found",
      () => Promise.resolve({ asOf: Date.now(), nextCursor: null, recipients: [] }),
      /could not find this recipient/,
    ],
  ])("when %s, opening the saved one says so", async (_, list, words) => {
    port.save.mockRejectedValue(refused(409, "recipient_already_saved"));
    openForm(null);
    fillNew();
    await press(button("Save"));
    port.list.mockImplementation(list);
    await press(await screen.findByRole("button", { name: "Open the saved one" }));
    expect(await screen.findByText(words)).toBeTruthy();
    expect(onOpen).not.toHaveBeenCalled();
  });

  test("editing sends only what changed, with the version that was read", async () => {
    openForm("r1");
    await waitFor(() => expect(field("Name").value).toBe("Achieng Odhiambo"));
    expect(screen.queryByLabelText("Phone number again")).toBeNull();
    type("Email, if you have it", "a@example.com");
    await press(button("Save"));
    expect(port.change).toHaveBeenCalledWith(
      { id: "r1", version: 3, email: "a@example.com" },
      expect.any(String),
    );
  });

  test("in a clash both numbers are written the same way", async () => {
    const values = { ...saved, phone: "+254712000999" };
    port.change.mockRejectedValueOnce(
      refused(409, "stale_version", {
        clash: { version: 4, saved_at: "2026-12-24T11:09:00Z", saved_by: null, values },
      }),
    );
    openForm("r1");
    await waitFor(() => expect(field("Phone number").value).toBe("0712 000 111"));
    type("Phone number", "0712000555");
    type("Phone number again", "0712000555");
    await press(button("Save"));
    expect(await screen.findByText("0712 000 555")).toBeTruthy();
    expect(screen.getByText("0712 000 999")).toBeTruthy();
    expect(document.body.textContent).not.toContain("+254");
  });

  test("a changed phone number has to be typed twice", async () => {
    openForm("r1");
    await waitFor(() => expect(field("Name").value).toBe("Achieng Odhiambo"));
    type("Phone number", "0712 000 333");
    await press(button("Save"));
    expect(screen.getByText("The two phone numbers are not the same.")).toBeTruthy();
    expect(port.change).not.toHaveBeenCalled();
  });

  test("a colleague's change is shown beside mine, and nothing typed is lost", async () => {
    const values = { ...saved, name: "Achieng Otieno", address: null };
    port.change.mockRejectedValueOnce(
      refused(409, "stale_version", {
        clash: {
          version: 4,
          saved_at: "2026-12-24T11:09:00Z",
          saved_by: { kind: "person", organisation_id: null, role: "seller_staff" } as never,
          values,
        },
      }),
    );
    openForm("r1");
    await waitFor(() => expect(field("Name").value).toBe("Achieng Odhiambo"));
    type("Name", "Achieng O.");
    await press(button("Save"));
    expect(await screen.findByText("Someone else changed this recipient")).toBeTruthy();
    expect(screen.getByText("Achieng O.")).toBeTruthy();
    expect(screen.getByText("Achieng Otieno")).toBeTruthy();
    expect(screen.getByText(/^Someone in your team saved a change/)).toBeTruthy();
    expect(screen.queryByText(/Seller staff/)).toBeNull();
    expect(document.activeElement?.textContent).toContain("Someone else changed this recipient");
    expect(screen.getByText("They also changed this, and you did not:")).toBeTruthy();
    expect(screen.getByText("Address").nextSibling?.textContent).toBe("None saved");
    await press(button("Reload and keep my choice"));
    expect(field("Name").value).toBe("Achieng O.");
    expect(port.change).toHaveBeenCalledTimes(1);
    await press(button("Save"));
    expect(port.change.mock.calls[1]?.[0]).toEqual({ id: "r1", version: 4, name: "Achieng O." });
    expect(port.change.mock.calls[1]?.[1]).not.toBe(port.change.mock.calls[0]?.[1]);
  });

  test.each([
    [refused(403, "missing_permission"), "You cannot change this"],
    [refused(429, "too_many_requests"), "Too many changes at once"],
    [refused(404, "recipient_not_found"), "This is no longer here"],
    [refused(422, "validation_failed", { reference: "E7K4MQ29" }), "This was not saved"],
  ])("%s keeps what was typed", async (error, title) => {
    port.save.mockRejectedValue(error);
    openForm(null);
    fillNew();
    await press(button("Save"));
    expect(await screen.findByText(title)).toBeTruthy();
    expect(field("Name").value).toBe("Brian Mutua");
  });

  test("without a network it cannot be saved, and says so", () => {
    openForm(null, {}, false);
    expect(button("Save")).toHaveProperty("disabled", true);
    expect(screen.getByText(/Saving needs a network/)).toBeTruthy();
  });

  test("one that is gone is told apart from an error", async () => {
    port.read.mockRejectedValue(refused(404, "recipient_not_found"));
    openForm("r1");
    expect(await screen.findByText("We could not find this recipient")).toBeTruthy();
  });
});

describe("deleting", () => {
  test("is not offered while the server cannot do it", async () => {
    openForm("r1");
    await waitFor(() => expect(field("Name").value).toBe("Achieng Odhiambo"));
    expect(screen.queryByRole("button", { name: "Delete this recipient" })).toBeNull();
  });

  test("states the consequence first, and a retry uses the same key", async () => {
    remove.mockRejectedValueOnce(lost());
    openForm("r1", { remove });
    await press(await screen.findByRole("button", { name: "Delete this recipient" }));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/This cannot be undone/)).toBeTruthy();
    expect(remove).not.toHaveBeenCalled();
    await press(dialog.getByRole("button", { name: "Delete" }));
    await press(await dialog.findByRole("button", { name: "Check again" }));
    expect(remove.mock.calls[1]).toEqual(remove.mock.calls[0]);
    expect(onDone).toHaveBeenCalledTimes(1);
  });
});

describe("the adapter", () => {
  test("enters an address and points to it under one intent, so a repeat makes one", async () => {
    const enterAddress = vi.fn(async () => ({ id: "a1" }));
    const saveRecipient = vi.fn(async () => ({ ...saved, address: null }));
    const adapter = recipientsAdapter({ enterAddress, saveRecipient } as unknown as ApiClient);
    const recipient = {
      name: "Brian",
      phone: { number: "0712 000 222", again: "0712 000 222" },
      email: null,
      address: { area: "Thika", text: "House 4", landmark: null },
    };
    await adapter.save(recipient, "key-1");
    await adapter.save(recipient, "key-1");
    expect(enterAddress.mock.calls).toEqual([
      [recipient.address, "key-1-address"],
      [recipient.address, "key-1-address"],
    ]);
    expect(saveRecipient).toHaveBeenLastCalledWith(
      expect.objectContaining({ address_id: "a1" }),
      "key-1",
    );
  });
});
