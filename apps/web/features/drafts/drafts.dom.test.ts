// @vitest-environment happy-dom
import { act, cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { button, lost, press, setScreen, showPage } from "../../lib/testing/page";
import { type Draft, newDraft } from "../booking/drafts";
import { deviceDrafts } from "../booking/draftStorage";
import { doorForm, fakeBookingPort, fakeStorage, receipt } from "../booking/testing";
import { useOutbox } from "../booking/useOutbox";
import { sampleAttempt } from "../demo/sampleBooking";
import { Drafts } from "./Drafts";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const owner = { personId: "p", organisationId: "o" };
let storage = fakeStorage();
let store = deviceDrafts(
  () => storage,
  window,
  () => Date.now(),
);
let port = fakeBookingPort();
let made = 0;
const draft = (more: Partial<Draft> = {}): Draft => ({
  ...newDraft(() => `draft-${(made += 1)}`, Date.now(), doorForm),
  ...more,
});
const keep = (...drafts: Draft[]) => drafts.forEach((one) => store.save(owner, one));
const kept = () => store.list(owner);

function Page({ online, canSend }: { online: boolean; canSend: boolean }) {
  const outbox = useOutbox({ store, book: port.book, owner, online });
  return createElement(Drafts, { port: outbox, online, canSend });
}
const open = (online = true, canSend = true) => showPage(createElement(Page, { online, canSend }));

beforeEach(() => {
  storage = fakeStorage();
  store = deviceDrafts(
    () => storage,
    window,
    () => Date.now(),
  );
  port = fakeBookingPort();
  setScreen("phone");
});
afterEach(cleanup);

describe("the drafts of this device", () => {
  test("each says when it was saved, that it is no booking, and leads to its price", () => {
    keep(draft({ id: "d1" }));
    open();
    expect(screen.getByText("1 draft")).toBeTruthy();
    expect(screen.getByText("Achieng Odhiambo")).toBeTruthy();
    expect(screen.getByText(/^Saved at \d\d:\d\d today$/)).toBeTruthy();
    expect(screen.getByText("Not sent yet")).toBeTruthy();
    expect(screen.getByText("Drafts live only on this phone")).toBeTruthy();
    const send = screen.getByRole("link", { name: "Send now: Achieng Odhiambo" });
    expect(send.getAttribute("href")).toBe("/book?draft=d1&step=review");
    const edit = screen.getByRole("link", { name: "Edit the draft for Achieng Odhiambo" });
    expect(edit.getAttribute("href")).toBe("/book?draft=d1");
    expect(port.book).not.toHaveBeenCalled();
  });

  test("none is said plainly, and drafts of other organisations are not forgotten", () => {
    store.save({ ...owner, organisationId: "other" }, draft());
    open();
    expect(screen.getByText("No drafts here")).toBeTruthy();
    expect(screen.getByText(/1 more is saved for your other organisations/)).toBeTruthy();
  });

  test("a browser that does not let us read is not the same as none", async () => {
    keep(draft());
    const blocked = vi.spyOn(storage, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    open();
    expect(screen.getByText("We could not read your drafts")).toBeTruthy();
    blocked.mockRestore();
    await press(button("Try again"));
    expect(screen.queryByText("We could not read your drafts")).toBeNull();
  });

  test("an old one asks to be checked first", () => {
    keep(draft({ savedAt: Date.now() - 5 * 24 * 60 * 60_000 }));
    open();
    expect(screen.getByText(/This is 5 days old/)).toBeTruthy();
  });

  test("each says when it is deleted, and the last day is said out loud", () => {
    const day = 24 * 60 * 60_000;
    keep(draft({ savedAt: Date.now() - 5 * day }));
    open();
    expect(
      screen.getByText(/^Deleted from this device on .+, \d\d:\d\d, if it is not sent\.$/),
    ).toBeTruthy();
    expect(screen.queryByText(/will be deleted within a day/)).toBeNull();
    cleanup();
    keep(draft({ savedAt: Date.now() - 6.5 * day }));
    open();
    expect(screen.getByText("1 draft will be deleted within a day")).toBeTruthy();
    expect(screen.getByText(/We keep drafts for 7 days/)).toBeTruthy();
    expect(kept()).toHaveLength(2);
  });

  test("without a network, or while booking is not allowed, nothing can be sent", () => {
    keep(draft());
    open(false);
    expect(screen.getByText(/Sending needs a network/)).toBeTruthy();
    expect(button(/^Send now/)).toHaveProperty("disabled", true);
    expect(screen.getByRole("link", { name: /^Edit/ })).toBeTruthy();
    cleanup();
    open(true, false);
    expect(button(/^Send now/)).toHaveProperty("disabled", true);
  });

  test("a refused one says why, with a reference, and has to be edited", () => {
    keep(
      draft({ refusal: { code: "location_unavailable", reference: "E7K4MQ29" } }),
      draft({ form: { ...doorForm, name: "Ali Hassan" } }),
    );
    open();
    expect(screen.getByText("1 draft was not accepted")).toBeTruthy();
    expect(screen.getByText(/E7K4.MQ29/)).toBeTruthy();
    expect(screen.getAllByRole("link", { name: /^Send now/ })).toHaveLength(1);
    expect(screen.getByRole("link", { name: "Edit the draft for Achieng Odhiambo" })).toBeTruthy();
  });
});

describe("a draft without an answer", () => {
  test("is asked about again with its own key, and is gone once it is booked", async () => {
    port.book.mockRejectedValue(lost());
    const sent = draft({ attempt: sampleAttempt(Date.now()) });
    keep(sent);
    open();
    const again = await screen.findByRole("button", { name: /^Check again/ });
    expect(screen.queryByRole("button", { name: /^Delete/ })).toBeNull();
    expect(screen.queryByRole("link", { name: /^Edit/ })).toBeNull();
    await waitFor(() => expect(port.book).toHaveBeenCalled());
    port.book.mockResolvedValue(receipt);
    await press(again);
    await waitFor(() => expect(kept()).toEqual([]));
    expect(new Set(port.book.mock.calls.map(([, key]) => key))).toEqual(new Set([sent.key]));
  });

  test("says it is being sent while it is", async () => {
    port.book.mockReturnValue(new Promise(() => undefined));
    keep(draft({ attempt: sampleAttempt(Date.now()) }));
    open();
    expect(await screen.findByText("Sending now. Keep this page open.")).toBeTruthy();
    expect(screen.queryByRole("button")).toBeNull();
  });

  test("too late to ask safely, it is never sent again", async () => {
    keep(draft({ attempt: sampleAttempt(Date.now() - 2 * 24 * 60 * 60_000) }));
    open();
    expect(screen.getByText(/can no longer check/)).toBeTruthy();
    expect(screen.queryByText(/^Deleted from this device/)).toBeNull();
    expect(screen.queryByRole("button", { name: /^Check again/ })).toBeNull();
    await act(async () => Promise.resolve());
    expect(port.book).not.toHaveBeenCalled();
  });
});

test("deleting says what is lost before it happens", async () => {
  keep(draft());
  open();
  await press(button("Delete the draft for Achieng Odhiambo"));
  const dialog = within(await screen.findByRole("dialog"));
  expect(dialog.getByText(/it cannot be brought back/)).toBeTruthy();
  expect(kept()).toHaveLength(1);
  await press(dialog.getByRole("button", { name: "Keep it" }));
  await waitFor(() =>
    expect(document.activeElement).toBe(button("Delete the draft for Achieng Odhiambo")),
  );
  await press(button("Delete the draft for Achieng Odhiambo"));
  await press(await screen.findByRole("button", { name: "Delete it" }));
  expect(kept()).toEqual([]);
  expect(screen.getByText("No drafts here")).toBeTruthy();
});
