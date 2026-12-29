// @vitest-environment happy-dom
import "../../lib/i18n/people";

import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { button, lost, press, refused, setScreen } from "../../lib/testing/page";
import { COLLEAGUE, staffElement } from "../../lib/testing/staff";
import { NoticeList } from "./NoticeList";
import type { NoticeKind, NoticesPort, StaffNotice } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/notices",
}));

const notice = (kind: string, change: Partial<StaffNotice> = {}): StaffNotice => ({
  ...{ id: kind, version: 1, kind: kind as NoticeKind, personId: COLLEAGUE, at: Date.now() },
  ...{ personName: "Paul Gitonga", requestId: null, seen: null, canPutAway: true },
  ...change,
});
const port = { list: vi.fn<NoticesPort["list"]>(), see: vi.fn<NoticesPort["see"]>() };
const answer = (...notices: StaffNotice[]) => ({ asOf: Date.now(), notices, nextCursor: null });

async function open(...notices: StaffNotice[]) {
  port.list.mockResolvedValue(answer(...notices));
  const page = createElement(NoticeList, { port, isSeen: false, onSeen: vi.fn() });
  render(staffElement(page, { role: "operations" }));
  await screen.findByText(/As of/);
}
const see = async () => {
  await press(button("I have looked into it"));
  const dialog = within(await screen.findByRole("dialog"));
  await press(dialog.getByRole("button", { name: "I have looked into it" }));
  return dialog;
};

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

test.each([
  ["emergency_admin", /was made administrator in an emergency$/, /call whoever runs the server/],
  ["first_colleague", /brought in the first colleague alone$/, /^If the colleague is you/],
  ["many_parcels", /saw very many recipients in one hour$/, /^Ask Paul Gitonga what it was for/],
  ["many_parcels_in_a_day", /in one day$/, /look at what they worked on that day/],
  ["new_approver", /can agree to things from now on$/, /^Read who asked and who agreed/],
  ["made_later", /^Something about Paul Gitonga$/, /^Open the person/],
])("%s says what happened and what to do", async (kind, title, todo) => {
  await open(notice(kind, { requestId: "r" }));
  expect(screen.getByRole("heading", { name: title })).toBeTruthy();
  expect(screen.getByText(todo)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Open Paul Gitonga" }).getAttribute("href")).toBe(
    `/users/${COLLEAGUE}`,
  );
  expect(screen.getByRole("link", { name: "Read who and why" }).getAttribute("href")).toBe(
    "/approvals/person/r",
  );
});

test("one is put away only after a question, with the version that was read", async () => {
  await open(notice("many_parcels", { version: 4 }));
  port.see.mockResolvedValue(null);
  port.list.mockResolvedValue(answer());
  await see();
  expect(port.see).toHaveBeenCalledExactlyOnceWith(
    { id: "many_parcels", version: 4 },
    expect.any(String),
  );
  expect(await screen.findByText("Put away")).toBeTruthy();
  expect(await screen.findByText("Nothing waits for somebody to look into it.")).toBeTruthy();
});

test("whoever took part cannot put it away, and is told that somebody else has to", async () => {
  await open(notice("new_approver", { canPutAway: false }));
  expect(screen.queryByRole("button", { name: "I have looked into it" })).toBeNull();
  expect(screen.getByText(/^You had a part in this, so somebody else/)).toBeTruthy();
});

test("a colleague who was first is shown, and nothing is sent again", async () => {
  await open(notice("many_parcels"));
  port.see.mockRejectedValue(refused(409, "already_seen"));
  port.list.mockResolvedValue(answer());
  await see();
  expect(await screen.findByText("A colleague looked into it already")).toBeTruthy();
  expect(port.see).toHaveBeenCalledTimes(1);
});

test("what is about yourself is refused in words", async () => {
  await open(notice("many_parcels"));
  port.see.mockRejectedValue(refused(403, "about_yourself"));
  const dialog = await see();
  expect(dialog.getByText("You had a part in this")).toBeTruthy();
});

test.each([
  [[], "The record changed after you asked"],
  [[notice("many_parcels")], "It has not happened so far"],
])("a lost answer is looked up in the list", async (left, says) => {
  await open(notice("many_parcels"));
  port.see.mockRejectedValue(lost());
  const dialog = await see();
  port.list.mockResolvedValue(answer(...left));
  await press(dialog.getByRole("button", { name: "See what happened" }));
  expect(await screen.findByText(says)).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
});

test("one that was looked into says by whom, and asks for nothing", async () => {
  await open(notice("many_parcels", { seen: { by: "x", byName: "Ruth Wambui", at: Date.now() } }));
  expect(screen.getByText(/^Ruth Wambui looked into it/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "I have looked into it" })).toBeNull();
});
