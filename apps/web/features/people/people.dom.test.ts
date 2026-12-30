// @vitest-environment happy-dom
import "../../lib/i18n/people";

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import { COLLEAGUE, ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { STAFF_ROLES } from "../../lib/navigation/roles";
import { AddPerson } from "./AddPerson";
import { peopleAdapter } from "./adapter";
import { ChangeRole } from "./ChangeRole";
import {
  canBeLookedFor,
  difference,
  marksOf,
  mayDo,
  peopleFilterFrom,
  peopleHref,
  phoneEnd,
  whyNotGive,
} from "./model";
import { PeopleList } from "./PeopleList";
import { PersonPage } from "./PersonPage";
import type { Around, HeldRole, PeoplePort, Person, PersonDetails, Role } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/users",
}));

const DAY = 86_400_000;
const role = (id: string, name: Role, change: Partial<HeldRole> = {}): HeldRole => ({
  ...{ id, version: 1, role: name, isActive: true, endsAt: null, since: Date.now() - DAY },
  ...change,
});
const person = (
  id: string,
  name: string,
  roles: HeldRole[],
  change: Partial<Person> = {},
): Person => ({
  ...{ id, name, phone: "+254700000431", roles, lastSignInAt: Date.now() - DAY },
  ...change,
});
const me = person(ME, "Naomi Chepkemoi", [role("m-me", "system_admin")]);
const paul = person("paul", "Paul Gitonga", [role("m-paul", "system_admin")]);
const amina = person(COLLEAGUE, "Amina Juma", [role("m-amina", "support", { version: 3 })]);
const mine = [{ id: ME, name: "Naomi Chepkemoi", isAdministrator: true }];
const theirs = [{ id: "paul", name: "Paul Gitonga", isAdministrator: true }];
const team: Around = {
  asOf: Date.now(),
  approvers: [...mine, ...theirs],
  ...{ isFirst: false, businesses: {}, unagreed: [] },
};
const business = {
  ...{ id: "s", name: "Njeri Fabrics", roles: ["seller_admin"] as const },
  ...{ hasAdministrator: true, isOnlyAdministrator: false },
};
const detailsOf = (one: Person, change: Partial<PersonDetails> = {}): PersonDetails => ({
  ...{ asOf: Date.now(), version: 1, person: one, around: team, waiting: null },
  history: { steps: [], hasMore: false },
  ...change,
});

const port = {
  list: vi.fn<PeoplePort["list"]>(),
  around: vi.fn<PeoplePort["around"]>(),
  person: vi.fn<PeoplePort["person"]>(),
  ask: vi.fn<PeoplePort["ask"]>(),
  endRole: vi.fn<PeoplePort["endRole"]>(),
};
const onFilter = vi.fn();
const onAsked = vi.fn();

async function openList(people: readonly Person[], around = team, options: StaffTesting = {}) {
  port.list.mockResolvedValue({ asOf: Date.now(), people, nextCursor: null });
  port.around.mockResolvedValue(around);
  const page = createElement(PeopleList, { port, filter: { view: "here", role: null }, onFilter });
  render(staffElement(page, { role: "system_admin", ...options }));
  await screen.findByText(/As of/);
}
async function openOne(details: PersonDetails, options: StaffTesting = {}) {
  port.person.mockResolvedValue(details);
  const page = createElement(PersonPage, { port, personId: details.person.id });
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
  test("has one row for a person, with every role, and shows no phone number", async () => {
    const two = person("d", "Daniel Kiplagat", [role("a", "support"), role("b", "finance")]);
    await openList([me, paul, two]);
    expect(await screen.findByText("Support, Finance")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Naomi Chepkemoi (you)" })).toBeTruthy();
    expect(document.body.textContent).not.toContain("431");
    expect(screen.queryByText("There is only one administrator")).toBeNull();
  });

  test("two people with one name are told apart inside the name, so the columns stay", async () => {
    const other = person("a2", "Amina Juma", [role("m-a2", "finance")], { phone: "+254711990431" });
    await openList([me, amina, other]);
    const twins = screen.getAllByRole("link", { name: /^Amina Juma, phone ends in \d+$/ });
    expect(new Set(twins.map((one) => one.textContent)).size).toBe(2);
  });

  test("whoever is administrator and operations is marked, not just able to sign in", async () => {
    const both = person("b", "Root", [role("1", "system_admin"), role("2", "operations")]);
    await openList([both, amina]);
    expect(screen.getByText("Administrator and operations")).toBeTruthy();
    expect(screen.getAllByText("Can sign in")).toHaveLength(1);
  });

  test("an administrator made in an emergency stands out, above the list and in it", async () => {
    const unagreed = [{ requestId: "r", roleId: "m-paul", how: "emergency" as const }];
    await openList([me, paul], { ...team, unagreed });
    expect(await screen.findByText("An administrator was made in an emergency")).toBeTruthy();
    expect(screen.getByText("Made in an emergency")).toBeTruthy();
  });

  test("the first day has a warning and a way to add the second person", async () => {
    await openList([me], { ...team, approvers: mine, isFirst: true });
    expect(await screen.findByText("There is only one administrator")).toBeTruthy();
    expect(screen.getByText(/^If you lose your phone/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Add a person" })).toBeTruthy();
  });

  test("what could not be checked is said, and never taken as fine", async () => {
    await openList([me], { ...team, approvers: null, businesses: null });
    expect(await screen.findByText(/^We could not check everything about the team/)).toBeTruthy();
    expect(screen.queryByText("There is only one administrator")).toBeNull();
  });

  test("operations may look and are not offered to add", async () => {
    await openList([me], team, { role: "operations" });
    expect(screen.queryByRole("link", { name: "Add a person" })).toBeNull();
  });

  test("a search that would match everyone is not sent", async () => {
    await openList([me, amina]);
    const box = "Name, or at least 4 digits of the phone number";
    type(box, "a");
    await press(button("Find"));
    expect(screen.getByText("Type at least 2 letters, or 4 digits.")).toBeTruthy();
    expect(port.list.mock.calls.every(([filter]) => filter.search === "")).toBe(true);
    type(box, "amina");
    await press(button("Find"));
    expect(port.list.mock.lastCall?.[0].search).toBe("amina");
    expect(screen.queryByText("Type at least 2 letters, or 4 digits.")).toBeNull();
  });
});

describe("one person", () => {
  test("a leaver is removed with a reason, and the page then says that they left", async () => {
    await openOne(detailsOf(amina));
    expect(screen.getByText("Finds any parcel and reads its story")).toBeTruthy();
    const dialog = await ask("Remove from our people");
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    why(dialog, "Left");
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    expect(dialog.getByText(/at least 5 letters/)).toBeTruthy();
    expect(port.endRole).not.toHaveBeenCalled();
    expect(dialog.getByText(/^Problems they had taken go back/)).toBeTruthy();
    why(dialog);
    port.endRole.mockResolvedValue(null);
    port.person.mockResolvedValue(detailsOf({ ...amina, roles: [] }, { version: 2 }));
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    expect(port.endRole).toHaveBeenCalledExactlyOnceWith(
      { roleId: "m-amina", version: 3, reason: "Left on Friday" },
      expect.any(String),
    );
    expect(await screen.findByText("Amina Juma was removed")).toBeTruthy();
    expect(await screen.findByText(/^This person does not work for us any more/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Give a role again" })).toBeTruthy();
  });

  test("one of two roles leaves the other, and says that it does not shut them out", async () => {
    const two = person(COLLEAGUE, "Daniel", [role("a", "support"), role("b", "finance")]);
    await openOne(detailsOf(two));
    const [first] = screen.getAllByRole("button", { name: "Take this role away" });
    await press(first as HTMLElement);
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/they can work as: Finance\.$/)).toBeTruthy();
    expect(dialog.getByText(/^They still work for us/)).toBeTruthy();
  });

  test("an invitation is taken back, not a colleague removed", async () => {
    const invited = [role("i", "maintenance", { isActive: false })];
    await openOne(detailsOf(person("i", "Peter", invited, { lastSignInAt: null })));
    const dialog = await ask("Take the invitation back");
    expect(dialog.queryByText(/signed out/)).toBeNull();
    expect(dialog.getByText("They can no longer accept it.")).toBeTruthy();
  });

  test("the last but one administrator can go, with a warning", async () => {
    await openOne(detailsOf(paul));
    const dialog = await ask("Remove from our people");
    expect(dialog.getByText(/^Only one administrator is left then/)).toBeTruthy();
  });

  test.each([
    ["yourself", me, team, {}, /^This is you\. Nobody takes away/],
    ["yourself, alone", me, { ...team, approvers: mine }, {}, /^This is you, and you are the only/],
    ["the last", paul, { ...team, approvers: theirs }, {}, /^This is the only administrator/],
    ["operations", amina, team, { role: "operations" }, /^You can read/],
  ] as const)("ending a role is not offered for %s", async (_, one, around, options, says) => {
    await openOne(detailsOf(one, { around }), options);
    expect(screen.getByText(says)).toBeTruthy();
    expect(endButtons()).toEqual([]);
    const change = screen.queryByRole("link", { name: "Change this role" });
    expect(change !== null).toBe(one === paul);
  });

  test.each([
    [409, "last_administrator", "This is the last administrator"],
    [403, "proof_needed", "Show that it is you first"],
  ])("a refusal (%i %s) says what to do", async (status, code, title) => {
    await openOne(detailsOf(paul));
    const dialog = await ask("Remove from our people");
    why(dialog);
    port.endRole.mockRejectedValue(refused(status, code));
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    expect(dialog.getByText(title)).toBeTruthy();
    expect(port.endRole).toHaveBeenCalledTimes(1);
  });

  test.each([
    [{ ...amina, roles: [] }, "The record changed after you asked"],
    [amina, "It has not happened so far"],
  ])("a lost answer is looked up by the role itself", async (now, says) => {
    await openOne(detailsOf(amina));
    const dialog = await ask("Remove from our people");
    why(dialog);
    port.endRole.mockRejectedValue(lost());
    await press(dialog.getByRole("button", { name: "Remove from our people" }));
    port.person.mockResolvedValue(detailsOf(now));
    await press(dialog.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText(says)).toBeTruthy();
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  test("a role that waits is shown with who asked, and no other can be asked for", async () => {
    const waiting = { id: "w", role: "finance", byName: "Paul Gitonga" } as const;
    await openOne(detailsOf(amina, { waiting }));
    expect(screen.getByText("Paul Gitonga asked for this role: Finance")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Change this role" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Give one more role" })).toBeNull();
    expect(button("Remove from our people")).toBeTruthy();
  });

  test.each([
    [business, /an administrator of the business removes them/],
    [{ ...business, isOnlyAdministrator: true }, /the only administrator there/],
    [{ ...business, hasAdministrator: false }, /the business has no administrator/],
  ])("somebody in a business as well hears how each way ends", async (one, says) => {
    await openOne(detailsOf(amina, { around: { ...team, businesses: { [COLLEAGUE]: [one] } } }));
    expect(screen.getByText("Njeri Fabrics, as Seller manager")).toBeTruthy();
    expect(screen.getByText(says)).toBeTruthy();
    expect(screen.getByText(/^If they stay with the business/)).toBeTruthy();
  });

  test.each([
    ["alone", "Nobody else agreed to this role"],
    ["emergency", "Made administrator in an emergency"],
  ] as const)("a role that was given %s says so and leads to who and why", async (how, says) => {
    const unagreed = [{ requestId: "r", roleId: "m-paul", how }];
    await openOne(detailsOf(paul, { around: { ...team, unagreed } }));
    expect(screen.getByText(says)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Read who and why" }).getAttribute("href")).toBe(
      "/approvals/person/r",
    );
  });

  test("the history names who did what, also from the server itself", async () => {
    const step = { role: "support", reason: null, at: Date.now() };
    const steps = [
      { ...step, id: "3", action: "member.something", byId: "x", byName: null },
      { ...step, id: "2", action: "organisation_member.seeded", byId: null, byName: null },
      { ...step, id: "1", action: "member.invited", byId: "paul", byName: "Paul Gitonga" },
    ];
    await openOne(detailsOf(amina, { history: { steps, hasMore: true } }));
    expect(screen.getByText("Something changed: Support")).toBeTruthy();
    expect(screen.getByText(/by somebody on the server$/)).toBeTruthy();
    expect(screen.getByText(/by Paul Gitonga$/)).toBeTruthy();
    expect(screen.getByText("Older steps are not shown.")).toBeTruthy();
  });
});

describe("adding somebody", () => {
  const REASON = "Why? The second person reads this";
  async function openAdd(around: Around, options: StaffTesting = {}) {
    port.around.mockResolvedValue(around);
    const page = createElement(AddPerson, { port, onAsked });
    render(staffElement(page, { role: "system_admin", ...options }));
    await screen.findByText(options.role ? /^You can read/ : "Who?");
  }
  const fill = () => {
    type("Full name", "Peter Kiprono");
    type("Phone number", "0700 000 455");
  };

  test("asks a second person, and says who that can be and what the role allows", async () => {
    await openAdd(team);
    await press(button("See what will happen"));
    expect(screen.queryByRole("dialog")).toBeNull();
    for (const missing of ["Write the name.", /^Write a whole phone number/, "Choose one."]) {
      expect(screen.getByText(missing)).toBeTruthy();
    }
    fill();
    fireEvent.click(screen.getByLabelText("Maintenance"));
    expect(screen.getByText("Reports faults at places, and clears them")).toBeTruthy();
    expect(screen.getByText(/^Only Paul Gitonga can agree now/)).toBeTruthy();
    type(REASON, "Starts on Monday");
    const dialog = await ask("See what will happen");
    expect(dialog.getByText("Nothing changes until a colleague agrees.")).toBeTruthy();
    port.ask.mockResolvedValue({ requestId: "r" });
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.ask.mock.calls[0]?.[0]).toEqual({
      who: { kind: "new", name: "Peter Kiprono", phone: "+254700000455" },
      ...{ role: "maintenance", reason: "Starts on Monday", isAlone: false },
    });
    expect(onAsked).toHaveBeenCalledWith("r");
  });

  test("the first administrator adds one person alone, who has to be able to agree later", async () => {
    await openAdd({ ...team, approvers: mine, isFirst: true });
    expect(screen.getByText(/^You are the first, so you can add one person alone/)).toBeTruthy();
    expect(screen.queryByLabelText("Support")).toBeNull();
    expect(screen.getByText(/^Support comes later/)).toBeTruthy();
    fill();
    fireEvent.click(screen.getByLabelText("Operations"));
    type("Why? It stays on record", "We start together");
    const dialog = await ask("See what will happen");
    expect(dialog.getByText("It stays on record that nobody else agreed.")).toBeTruthy();
    port.ask.mockResolvedValue({ requestId: null });
    await press(dialog.getByRole("button", { name: "Add this person" }));
    expect(port.ask.mock.calls[0]?.[0].isAlone).toBe(true);
    expect(onAsked).toHaveBeenCalledWith(null);
  });

  test("with nobody left who can agree it says that this would wait", async () => {
    await openAdd({ ...team, approvers: mine });
    expect(screen.getByText(/^Nobody else can agree now/)).toBeTruthy();
  });

  test("a lost answer leads to the requests, and repeating uses the same key", async () => {
    await openAdd(team);
    fill();
    fireEvent.click(screen.getByLabelText("Maintenance"));
    type(REASON, "Starts on Monday");
    const dialog = await ask("See what will happen");
    port.ask.mockRejectedValue(lost());
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(dialog.getByRole("link", { name: "See what happened" }).getAttribute("href")).toBe(
      "/approvals?about=people",
    );
    const [, key] = port.ask.mock.calls[0] ?? [];
    await press(dialog.getByRole("button", { name: /^Ask again/ }));
    expect(port.ask.mock.calls[1]?.[1]).toBe(key);
  });

  test("operations cannot ask", async () => {
    await openAdd(team, { role: "operations" });
    expect(screen.queryByLabelText("Full name")).toBeNull();
  });
});

describe("changing a role", () => {
  async function openChange(details: PersonDetails, insteadId: string | null) {
    port.person.mockResolvedValue(details);
    const personId = details.person.id;
    const page = createElement(ChangeRole, { port, personId, insteadId, onAsked });
    render(staffElement(page, { role: "system_admin" }));
    await screen.findByText(/As of/);
  }

  test("shows what is gained and lost, and sends which role it replaces", async () => {
    await openChange(detailsOf(amina), "m-amina");
    expect(screen.queryByLabelText("Support")).toBeNull();
    fireEvent.click(screen.getByLabelText("Operations"));
    expect(screen.getByText("Opens, changes and closes places")).toBeTruthy();
    expect(screen.getByText("Decides which record counts when two disagree")).toBeTruthy();
    type("Why? The second person reads this", "Moves to operations");
    const dialog = await ask("See what will happen");
    expect(dialog.getByText(/They are signed out everywhere then/)).toBeTruthy();
    port.ask.mockResolvedValue({ requestId: "r" });
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.ask.mock.calls[0]?.[0].who).toEqual({
      ...{ kind: "instead", roleId: "m-amina", version: 3 },
    });
  });

  test("an administrator can become operations, and never have both", async () => {
    await openChange(detailsOf(paul), null);
    expect(screen.queryByLabelText("Operations")).toBeNull();
    expect(screen.getByText(/^Operations is not possible/)).toBeTruthy();
    cleanup();
    await openChange(detailsOf(paul), "m-paul");
    expect(screen.getByLabelText("Operations")).toBeTruthy();
  });

  test("is never offered for yourself, nor for a role that has gone", async () => {
    await openChange(detailsOf(me), "m-me");
    expect(screen.getByText(/^This is you\. Nobody gives themselves a role/)).toBeTruthy();
    cleanup();
    await openChange(detailsOf(amina), "gone");
    expect(screen.getByText(/^This role has changed or ended/)).toBeTruthy();
    expect(screen.queryByText("Why, and who agrees")).toBeNull();
  });
});

describe("the rules", () => {
  test("every role that can be given is explained", () => {
    for (const key of STAFF_ROLES) expect(mayDo(key).length, key).toBeGreaterThan(0);
    expect(mayDo("something_new")).toEqual([]);
  });

  test("a role that cannot be given says why", () => {
    const given = (one: Role, kept: Role[], isAlone = false) => whyNotGive(one, { kept, isAlone });
    expect(given("operations", ["system_admin"])).toBe("apart");
    expect(given("support", ["support"])).toBe("has");
    expect(given("support", [], true)).toBe("cannotAgree");
    expect(given("operations", ["support"])).toBeNull();
  });

  test("what two roles share is neither gained nor lost", () => {
    const found = difference(["support"], ["operations"], createTranslator("en"));
    const shared = "Makes new codes, and answers what a colleague asks";
    expect(difference([], ["maintenance"], createTranslator("en")).gained).toEqual([
      "Reports faults at places, and clears them",
    ]);
    expect([...found.gained, ...found.lost]).not.toContain(shared);
  });

  test("marks come before the plain state", () => {
    const both = person("b", "R", [role("1", "system_admin"), role("2", "operations")]);
    const around = { ...team, businesses: { b: [business] } };
    expect(marksOf(both, around, Date.now())).toEqual(["bothRoles", "business"]);
    expect(marksOf({ ...both, roles: [] }, null, Date.now())).toEqual(["left"]);
    const invited = person("i", "I", [role("1", "support", { isActive: false })]);
    expect(marksOf(invited, null, Date.now())).toEqual(["invited"]);
  });

  test("a number is shown only as far as it tells two people apart", () => {
    expect(phoneEnd("+254711397206", ["+254711531206"])).toBe("7206");
    expect(phoneEnd("+254711397206", ["+254711000001"])).toBe("206");
    expect(phoneEnd("+254711397206", ["+254711397206"])).toBe("+254711397206");
  });

  test.each([
    ["am", true],
    ["a", false],
    ["0431", true],
    ["043", false],
    ["+254 7", true],
  ])("%j can be looked for: %s", (text, can) => {
    expect(canBeLookedFor(text)).toBe(can);
  });

  test("the filter is in the address, and nothing else gets through it", () => {
    const filter = { view: "left", role: "support" } as const;
    const query = Object.fromEntries(new URL(peopleHref(filter), "https://x.example").searchParams);
    expect(peopleFilterFrom(query)).toEqual(filter);
    expect(peopleFilterFrom({ show: "all", role: "seller_admin" })).toEqual({
      ...{ view: "here", role: null },
    });
  });
});

describe("what is asked of the server", () => {
  const as_of = "2026-12-24T08:00:00Z";
  const roleItem = (id: string, name: string, status = "active") => ({
    ...{ member_id: id, version: 2, role: name, status, since: as_of },
  });
  const item = (id: string, roles: object[]) => ({
    ...{ id, full_name: id, phone: "+254700000431", state: "active", roles },
    last_sign_in_at: null,
  });
  const page = (items: object[]) => ({ as_of, items, next_cursor: null });
  const { signal } = new AbortController();
  function adapterWith(answers: Record<string, unknown>, managesStaff = true) {
    const asks: string[] = [];
    const sent: unknown[] = [];
    const api = {
      read: (path: string, _signal: AbortSignal, query: Record<string, unknown> = {}) => {
        const key = [path, query.role, query.status].filter(Boolean).join(" ");
        asks.push(key);
        const answer = answers[key] ?? answers[path];
        return answer ? Promise.resolve(answer) : Promise.reject(lost());
      },
      write: (method: string, path: string, _key: string, body: unknown) => {
        sent.push([method, path, body]);
        return Promise.resolve({ id: "r" });
      },
    } as unknown as ApiClient;
    const reader = { organisationId: "o", personId: "me", managesStaff };
    return { asks, sent, adapter: peopleAdapter(api, reader) };
  }
  const nothing = { "/staff": page([]), "/staff-requests": page([]), "/staff-conflicts": page([]) };

  test("roles that ended are left out, and the strongest comes first", async () => {
    const found = item("a", [
      roleItem("1", "finance", "removed"),
      roleItem("2", "support"),
      roleItem("3", "system_admin"),
    ]);
    const { adapter } = adapterWith({ "/staff": page([found]) });
    const { people } = await adapter.list({ view: "here", role: null, search: "" }, null, signal);
    expect(people[0]?.roles.map((one) => one.role)).toEqual(["system_admin", "support"]);
  });

  test("you are the first only while nobody else is here or invited who could agree", async () => {
    const administrators = page([item("me", [roleItem("1", "system_admin")])]);
    const alone = { ...nothing, "/staff system_admin": administrators };
    expect((await adapterWith(alone).adapter.around(signal)).isFirst).toBe(true);
    const invited = page([item("x", [roleItem("2", "operations", "invited")])]);
    const answers = { ...alone, "/staff operations": invited };
    const second = await adapterWith(answers).adapter.around(signal);
    expect(second.isFirst).toBe(false);
    expect(second.approvers?.map(({ id }) => id)).toEqual(["me"]);
    const unread = await adapterWith({ ...nothing, "/staff": undefined }).adapter.around(signal);
    expect(unread).toMatchObject({ isFirst: false, approvers: null });
  });

  test("whoever may not manage staff does not ask who is in a business", async () => {
    const { adapter, asks } = adapterWith(nothing, false);
    expect((await adapter.around(signal)).businesses).toEqual({});
    expect(asks).not.toContain("/staff-conflicts");
  });

  test("a request that waits is found by the role or the number, and unread is not none", async () => {
    const one = { as_of, ...item("a", [roleItem("1", "support")]) };
    const answers = { ...nothing, "/staff/a": one };
    const request = { id: "r", role: "finance", requested_by_name: "Paul", status: "open" };
    const waitingIn = async (from: Record<string, unknown>) =>
      (await adapterWith(from).adapter.person("a", signal)).waiting;
    const open = (change: object) =>
      waitingIn({ ...answers, "/staff-requests open": page([{ ...request, ...change }]) });
    expect(await open({ member_id: "1", phone: null })).toMatchObject({ id: "r" });
    expect(await open({ member_id: null, phone: one.phone })).toMatchObject({ byName: "Paul" });
    expect(await open({ member_id: null, phone: "+254700000432" })).toBeNull();
    expect(await waitingIn({ ...answers, "/staff-requests": undefined })).toBe("unread");
  });

  test("a newcomer, a change and the first colleague each go their own way", async () => {
    const { adapter, sent } = adapterWith(nothing);
    const asked = { role: "operations", reason: "Why", isAlone: false } as const;
    const who = { kind: "new", name: "Peter", phone: "+254700000455" } as const;
    await adapter.ask({ ...asked, who }, "k");
    await adapter.ask({ ...asked, who: { kind: "instead", roleId: "m", version: 3 } }, "k");
    const alone = await adapter.ask({ ...asked, who, isAlone: true }, "k");
    expect(alone).toEqual({ requestId: null });
    const wanted = { role: "operations", reason: "Why" };
    const named = { full_name: "Peter", phone: "+254700000455" };
    const member = { id: "m", version: 3 };
    expect(sent).toEqual([
      ["POST", "/staff-requests", { organisation_id: "o", ...named, ...wanted }],
      ["POST", "/staff-requests", { organisation_id: "o", member, ...wanted }],
      ["POST", "/organisations/o/members", { ...named, ...wanted }],
    ]);
  });
});

test("an invitation says until when it can be accepted, and when that is over", async () => {
  const invited = (endsAt: number) =>
    person("i", "Peter Kiprono", [role("m-i", "maintenance", { isActive: false, endsAt })]);
  const show = async (shown: Person) => {
    port.person.mockResolvedValue(detailsOf(shown));
    render(
      staffElement(createElement(PersonPage, { port, personId: "i" }), { role: "system_admin" }),
    );
    await screen.findByText(/As of/);
  };
  await show(invited(Date.now() + DAY));
  expect(screen.getByText(/They can accept until/)).toBeTruthy();
  cleanup();
  await show(invited(Date.now() - DAY));
  expect(screen.getByText("The invitation has ended")).toBeTruthy();
  expect(screen.getByText(/^Nobody accepted in time/)).toBeTruthy();
});
