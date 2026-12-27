// @vitest-environment happy-dom
import "../../lib/i18n/people";

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import { COLLEAGUE, ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { ROLE_KEYS } from "../../lib/navigation/roles";
import { peopleAdapter } from "./adapter";
import { mayDo } from "./model";
import { PeopleList } from "./PeopleList";
import { PersonPage } from "./PersonPage";
import type { HeldRole, People, PeoplePort, Person } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/users",
}));

const role = (id: string, name: string, change: Partial<HeldRole> = {}): HeldRole => ({
  ...{ id, version: 1, role: name, isActive: true, addedAt: Date.now() - 86_400_000 },
  ...change,
});
const person = (id: string, name: string, roles: HeldRole[], change: Partial<Person> = {}) => ({
  ...{ id, name, phone: "+254700000431", roles, businesses: [] },
  ...change,
});
const me = person(ME, "Naomi Chepkemoi", [role("m-me", "system_admin")]);
const paul = person("paul", "Paul Gitonga", [role("m-paul", "system_admin")]);
const amina = person(COLLEAGUE, "Amina Juma", [role("m-amina", "support", { version: 3 })]);
const everyone = (...people: Person[]): People => ({
  ...{ asOf: Date.now(), version: 1, people, isWhole: true, areBusinessesRead: true },
});
const port = { load: vi.fn<PeoplePort["load"]>(), endRole: vi.fn<PeoplePort["endRole"]>() };

async function open(people: People, id: string | null, options: StaffTesting = {}) {
  port.load.mockResolvedValue(people);
  const page = id
    ? createElement(PersonPage, { port, personId: id })
    : createElement(PeopleList, { port });
  render(staffElement(page, { role: "system_admin", ...options }));
  await screen.findByText(/As of/);
}
const endButtons = () =>
  screen.queryAllByRole("button", { name: /^(Remove from|Take (this|the))/ });
const ask = async (name: string) => {
  await press(button(name));
  return within(await screen.findByRole("dialog"));
};
const why = (dialog: ReturnType<typeof within>, text = "Left on Friday") =>
  fireEvent.change(dialog.getByLabelText("Why?"), { target: { value: text } });

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("the list", () => {
  test("has one line for a person, with every role, and hides phone numbers", async () => {
    const two = person("d", "Daniel Kiplagat", [role("a", "support"), role("b", "finance")]);
    await open(everyone(me, paul, two), null);
    expect(screen.getByText("3 people")).toBeTruthy();
    expect(screen.getByText("Support, Finance")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Naomi Chepkemoi (you)" })).toBeTruthy();
    expect(document.body.textContent).not.toContain("431");
    expect(screen.queryByText("There is only one administrator")).toBeNull();
    type("Find a person", "kip dan");
    expect(screen.getByText("1 person")).toBeTruthy();
    type("Find a person", "nobody");
    expect(screen.getAllByText("Nobody has this name.").length).toBeGreaterThan(0);
  });

  test("two people with one name are told apart by the end of their number", async () => {
    const other = person("a2", "Amina Juma", [role("m-a2", "rider")], { phone: "+254700000977" });
    await open(everyone(me, paul, amina, other), null);
    expect(screen.getByText("Phone ends in 431")).toBeTruthy();
    expect(screen.getByText("Phone ends in 977")).toBeTruthy();
  });

  test("on the first day warns whoever is the only administrator", async () => {
    const invited = person("i", "Peter Kiprono", [role("i", "system_admin", { isActive: false })]);
    await open(everyone(me, invited), null);
    expect(screen.getByText("There is only one administrator")).toBeTruthy();
    expect(screen.getByText(/^If you lose your phone/)).toBeTruthy();
    expect(screen.getByText("Has not accepted yet")).toBeTruthy();
  });

  test("never warns about a last administrator when not everyone was read", async () => {
    await open({ ...everyone(me), isWhole: false }, null);
    expect(screen.queryByText("There is only one administrator")).toBeNull();
    expect(screen.getByText(/^There are more people than this page reads/)).toBeTruthy();
  });

  test("puts whoever is also in a business first, and says when that is not known", async () => {
    const businesses = [{ id: "s", name: "Njeri Fabrics", roles: ["seller_admin"] }];
    await open(everyone(me, paul, { ...amina, businesses }), null);
    expect(screen.getByText("1 person works for us and for a business")).toBeTruthy();
    expect(within(screen.getAllByRole("listitem")[0] as HTMLElement).getByText("Amina Juma"));
    cleanup();
    await open({ ...everyone(me, paul), areBusinessesRead: false }, null);
    expect(screen.getByText("We could not check who also belongs to a business.")).toBeTruthy();
  });
});

describe("ending what somebody may do", () => {
  test("a leaver is removed with a reason, and the page says that they are gone", async () => {
    await open(everyone(me, paul, amina), COLLEAGUE);
    expect(screen.getByText("Finds any parcel and reads its story")).toBeTruthy();
    const dialog = await ask("Remove from our people");
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    expect(port.endRole).not.toHaveBeenCalled();
    why(dialog);
    port.endRole.mockResolvedValue(null);
    port.load.mockResolvedValue(everyone(me, paul));
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    expect(port.endRole).toHaveBeenCalledExactlyOnceWith(
      { roleId: "m-amina", version: 3, reason: "Left on Friday" },
      expect.any(String),
    );
    expect(await screen.findByText("Amina Juma was removed")).toBeTruthy();
    expect(await screen.findByText("Not one of our people")).toBeTruthy();
  });

  test("one of two roles leaves the other, and says that it does not shut them out", async () => {
    const two = person(COLLEAGUE, "Daniel", [role("a", "support"), role("b", "finance")]);
    await open(everyone(me, paul, two), COLLEAGUE);
    const [first] = screen.getAllByRole("button", { name: "Take this role away" });
    await press(first as HTMLElement);
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/they can work as: Finance\.$/)).toBeTruthy();
    expect(dialog.getByText(/^They still work for us/)).toBeTruthy();
  });

  test("an invitation is taken back, not a colleague removed", async () => {
    const invited = person("i", "Peter", [role("i", "maintenance", { isActive: false })]);
    await open(everyone(me, paul, invited), "i");
    const dialog = await ask("Take the invitation back");
    expect(dialog.queryByText(/signed out/)).toBeNull();
    expect(dialog.getByText("They can no longer accept it.")).toBeTruthy();
  });

  test("the last but one administrator can go, with a warning", async () => {
    await open(everyone(me, paul), "paul");
    const dialog = await ask("Remove from our people");
    expect(dialog.getByText(/^Only one administrator is left then/)).toBeTruthy();
  });

  test.each([
    ["yourself", everyone(me, paul), ME, {}, /^This is you\. Nobody takes away/],
    ["yourself, alone", everyone(me), ME, {}, /^This is you, and you are the only/],
    ["the only administrator", everyone(paul), "paul", {}, /^This is the only administrator/],
    ["without the right", everyone(me, amina), COLLEAGUE, { role: "support" }, /^You can read/],
  ] as const)("is not offered for %s", async (_, people, id, options, says) => {
    await open(people, id, options);
    expect(screen.getByText(says)).toBeTruthy();
    expect(endButtons()).toEqual([]);
  });

  test.each([
    [409, "last_administrator", "This is the last administrator"],
    [403, "proof_needed", "Show that it is you first"],
  ])("a refusal (%i %s) says what to do, and keeps the reason", async (status, code, title) => {
    await open(everyone(me, paul), "paul");
    const dialog = await ask("Remove from our people");
    why(dialog);
    port.endRole.mockRejectedValue(refused(status, code));
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    expect(dialog.getByText(title)).toBeTruthy();
    expect(port.endRole).toHaveBeenCalledTimes(1);
  });

  test.each([
    [[me, paul], "The record changed after you asked"],
    [[me, paul, amina], "It has not happened so far"],
  ])("a lost answer is looked up by the role itself", async (people, says) => {
    await open(everyone(me, paul, amina), COLLEAGUE);
    const dialog = await ask("Remove from our people");
    why(dialog);
    port.endRole.mockRejectedValue(lost());
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    port.load.mockResolvedValue(everyone(...people));
    await press(dialog.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText(says)).toBeTruthy();
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });
});

test("somebody in a business as well hears both ways out", async () => {
  const businesses = [{ id: "s", name: "Njeri Fabrics", roles: ["seller_admin"] }];
  await open(everyone(me, paul, { ...amina, businesses }), COLLEAGUE);
  expect(screen.getByText("Njeri Fabrics, as Seller manager")).toBeTruthy();
  expect(screen.getByText(/^If they stay with us/)).toBeTruthy();
  expect(button("Remove from our people")).toBeTruthy();
});

test("every role of our own is explained", () => {
  for (const key of ["system_admin", "operations", "support", "finance", "maintenance", "rider"]) {
    expect(ROLE_KEYS).toContain(key);
    expect(mayDo(key).length, key).toBeGreaterThan(1);
  }
  expect(mayDo("something_new")).toEqual([]);
});

describe("what is asked of the server", () => {
  const as_of = "2026-12-24T08:00:00Z";
  const member = (id: string, user_id: string, name: string) => ({
    ...{ id, user_id, full_name: "Amina", phone: null, role: name, status: "active" },
    ...{ version: 2, created_at: as_of },
  });
  const both = {
    as_of,
    next_cursor: null,
    items: [
      {
        id: "u",
        organisations: [
          {
            id: "s",
            name: "Njeri Fabrics",
            kind: "seller",
            status: "active",
            roles: ["seller_admin"],
          },
        ],
      },
    ],
  };
  const adapterWith = (managesStaff: boolean, conflicts: () => Promise<unknown>) => {
    const asks: string[] = [];
    const api = {
      read: (path: string, _signal: AbortSignal, query?: { cursor?: string | null }) => {
        asks.push(path);
        if (path === "/staff-conflicts") return conflicts();
        return Promise.resolve(
          query?.cursor
            ? { as_of, items: [member("2", "u", "system_admin")], next_cursor: null }
            : { as_of, items: [member("1", "u", "support")], next_cursor: "more" },
        );
      },
    } as unknown as ApiClient;
    return { asks, adapter: peopleAdapter(api, { organisationId: "o", managesStaff }) };
  };
  const { signal } = new AbortController();

  test("the roles of one person are gathered from every page, the strongest first", async () => {
    const { adapter } = adapterWith(true, () => Promise.resolve(both));
    const { people, isWhole } = await adapter.load(signal);
    expect(isWhole).toBe(true);
    expect(people).toHaveLength(1);
    expect(people[0]?.roles.map(({ role: name }) => name)).toEqual(["system_admin", "support"]);
    expect(people[0]?.businesses.map(({ name }) => name)).toEqual(["Njeri Fabrics"]);
  });

  test("whoever may not manage staff does not ask who is in a business", async () => {
    const { adapter, asks } = adapterWith(false, () => Promise.reject(lost()));
    expect((await adapter.load(signal)).areBusinessesRead).toBe(true);
    expect(asks).not.toContain("/staff-conflicts");
  });

  test("a check that failed is not taken as nobody", async () => {
    const { adapter } = adapterWith(true, () => Promise.reject(lost()));
    const found = await adapter.load(signal);
    expect(found.areBusinessesRead).toBe(false);
    expect(found.people).toHaveLength(1);
  });
});
