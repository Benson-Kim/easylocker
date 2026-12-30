// @vitest-environment happy-dom
import { act, cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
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
import { teamAdapter } from "./adapter";
import { removalOrder, roleStep } from "./model";
import type { HeldRole, TeamMember, TeamPort } from "./port";
import { Team } from "./Team";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const held = (memberId: string, role: string, status = "active", version = 1): HeldRole => ({
  memberId,
  version,
  role,
  status,
  since: Date.parse("2026-12-23T08:00:00Z"),
});
const person = (personId: string, name: string, ...roles: HeldRole[]): TeamMember => ({
  personId,
  name,
  phone: "+254700000401",
  roles,
});
const you = person("you", "Grace Njeri", held("m1", "seller_admin"));
const samuel = person("samuel", "Samuel Njoroge", held("m3", "seller_admin"));
const mary = person("mary", "Mary Akoth", held("m4", "seller_staff", "active", 7));
const daniel = person("daniel", "Daniel Otieno", held("m5", "seller_staff", "invited"));

const list = vi.fn<TeamPort["list"]>();
const invite = vi.fn<TeamPort["invite"]>();
const setRole = vi.fn<TeamPort["setRole"]>();
const remove = vi.fn<TeamPort["remove"]>();
const inClash = vi.fn<TeamPort["inClash"]>();
const onOwnRoleChanged = vi.fn();

const team = (...members: TeamMember[]) => ({ asOf: Date.now(), nextCursor: null, members });
const open = (more: { canManage?: boolean; online?: boolean } = {}, language: "en" | "sw" = "en") =>
  showPage(
    createElement(Team, {
      port: { list, invite, setRole, remove, inClash },
      online: true,
      personId: "you",
      organisationName: "Njeri Fabrics",
      canManage: true,
      signInHref: "/sign-in?next=%2Fteam",
      onOwnRoleChanged,
      ...more,
    }),
    language,
  );
const dialog = () => screen.findByRole("dialog");
const inDialog = async (name: string) => within(await dialog()).getByRole("button", { name });
const choose = async (name: RegExp) => press(within(await dialog()).getByRole("radio", { name }));

beforeEach(() => {
  vi.clearAllMocks();
  list.mockReset().mockResolvedValue(team(daniel, mary, samuel, you));
  invite.mockReset().mockResolvedValue(held("m9", "seller_staff", "invited"));
  setRole.mockReset().mockResolvedValue(held("m4", "seller_admin"));
  remove.mockReset().mockResolvedValue({});
  inClash.mockReset().mockReturnValue(null);
  setScreen("phone");
});
afterEach(cleanup);

describe("the list", () => {
  test("starts with you, ends with invitations, and says who may do what", async () => {
    open();
    await screen.findByText("Mary Akoth");
    expect(screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent)).toEqual([
      "Grace Njeri (you)",
      "Mary Akoth",
      "Samuel Njoroge",
      "Daniel Otieno",
    ]);
    expect(screen.queryByRole("button", { name: "Remove Grace Njeri" })).toBeNull();
    expect(button("Change role: Grace Njeri")).toBeTruthy();
    expect(screen.getByText(/Invited 23 December. Has not answered yet/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Change role: Daniel Otieno" })).toBeNull();
  });

  test("the only administrator is told why they stay, and gets no button that would fail", async () => {
    list.mockResolvedValue(team(mary, you));
    open();
    expect(await screen.findByText(/^The only administrator, so/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Change role: Grace Njeri" })).toBeNull();
    expect(button("Remove Mary Akoth")).toBeTruthy();
  });

  test("the only administrator cannot be removed by anyone else either", async () => {
    const me = person("you", "Grace Njeri", held("m1", "seller_staff"));
    list.mockResolvedValue(
      team(me, person("s", "Samuel Njoroge", held("m3", "seller_admin")), mary),
    );
    open();
    expect(await screen.findByText(/^The only administrator, so/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Remove Samuel Njoroge" })).toBeNull();
    expect(button("Remove Mary Akoth")).toBeTruthy();
  });

  test("on one page of several nobody is called the only administrator", async () => {
    list.mockResolvedValue({ ...team(mary, you), nextCursor: "more" });
    open();
    await screen.findByText("Mary Akoth");
    expect(screen.queryByText(/^The only administrator/)).toBeNull();
  });

  test("whoever may only look gets no controls", async () => {
    open({ canManage: false });
    await screen.findByText("Mary Akoth");
    expect(screen.queryAllByRole("button")).toEqual([]);
  });

  test("staff cannot raise themselves, whatever the server lets them see", async () => {
    list.mockResolvedValue(team(person("you", "Grace Njeri", held("m1", "seller_staff")), samuel));
    open();
    await screen.findByText("Grace Njeri (you)");
    expect(screen.queryByRole("button", { name: "Change role: Grace Njeri" })).toBeNull();
  });
});

describe("inviting", () => {
  const fill = async (name: string, phone: string) => {
    open();
    await press(await screen.findByRole("button", { name: "Invite someone" }));
    await dialog();
    type("Their name", name);
    type("Phone number", phone);
  };

  test("says what each role can do, starts with the smaller one, and promises no message", async () => {
    await fill("Peter Mwangi", "0700 000 455");
    const box = within(await dialog());
    expect(box.getByText(/adds or removes people/)).toBeTruthy();
    expect(box.getByText(/Cannot open the organisation/)).toBeTruthy();
    expect(box.getByText(/We do not send a message/)).toBeTruthy();
    expect(box.getByRole<HTMLInputElement>("radio", { name: /^Staff/ }).checked).toBe(true);
    await press(await inDialog("Invite"));
    expect(invite.mock.calls[0]?.[0]).toEqual({
      name: "Peter Mwangi",
      phone: "0700 000 455",
      role: "seller_staff",
    });
    expect(await screen.findByText("Peter Mwangi is invited")).toBeTruthy();
    expect(list.mock.calls.length).toBeGreaterThan(1);
  });

  test("somebody who works here already is added at once, and the page says so", async () => {
    invite.mockResolvedValue(held("m9", "seller_admin"));
    await fill("Mary", "0700 000 415");
    await choose(/^Administrator/);
    await press(await inDialog("Invite"));
    expect(await screen.findByText("Mary has the role now")).toBeTruthy();
    expect(screen.queryByText(/is invited/)).toBeNull();
  });

  test("mistakes are named before anything is sent", async () => {
    await fill(" ", "12345");
    await press(await inDialog("Invite"));
    expect(invite).not.toHaveBeenCalled();
    expect(screen.getByText("Type their name.")).toBeTruthy();
    expect(document.activeElement).toBe(field("Their name"));
  });

  test("a second invitation to the same person is explained", async () => {
    invite.mockRejectedValue(refused(409, "already_a_member"));
    await fill("Daniel", "0700 000 431");
    await press(await inDialog("Invite"));
    expect(await screen.findByText("This person is already here")).toBeTruthy();
  });

  test("after a lost answer it is asked again under the same key, and cannot be changed", async () => {
    invite.mockRejectedValueOnce(lost());
    await fill("Peter", "0700 000 455");
    await press(await inDialog("Invite"));
    expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
    expect(field("Phone number").disabled).toBe(true);
    await press(await inDialog("Check again"));
    const keys = invite.mock.calls.map(([, key]) => key);
    expect(keys).toHaveLength(2);
    expect(keys[0]).toBe(keys[1]);
  });
});

describe("changing a role", () => {
  test("one write leads from any role to any other", () => {
    const both = person("x", "X", held("a", "seller_admin"), held("s", "seller_staff"));
    expect(roleStep(mary, "seller_admin")).toEqual({
      kind: "change",
      memberId: "m4",
      version: 7,
      role: "seller_admin",
    });
    expect(roleStep(both, "seller_staff")).toEqual({ kind: "drop", memberId: "a", version: 1 });
    expect(roleStep(both, "seller_admin")).toBeNull();
    expect(roleStep(mary, "seller_staff")).toBeNull();
    expect(roleStep(person("r", "R", held("r", "rider")), "seller_admin")).toBeNull();
  });

  test("stepping down says what is lost, and then opens the pages again", async () => {
    open();
    await press(await screen.findByRole("button", { name: "Change role: Grace Njeri" }));
    await choose(/^Staff/);
    expect(screen.getByText(/Only another administrator can change it back/)).toBeTruthy();
    expect(onOwnRoleChanged).not.toHaveBeenCalled();
    await press(await inDialog("Save"));
    expect(onOwnRoleChanged).toHaveBeenCalledTimes(1);
  });

  test("two administrators who step down at once leave one, who is told", async () => {
    setRole.mockRejectedValue(refused(409, "last_administrator"));
    open();
    await press(await screen.findByRole("button", { name: "Change role: Grace Njeri" }));
    await choose(/^Staff/);
    await press(await inDialog("Save"));
    expect(await screen.findByText(/^You are the only administrator/)).toBeTruthy();
    expect(onOwnRoleChanged).not.toHaveBeenCalled();
    await waitFor(() => expect(list.mock.calls.length).toBeGreaterThan(2));
  });

  test("somebody else's change is shown, and keeping one's own uses the newer copy", async () => {
    const both = person("z", "Zawadi", held("a", "seller_admin"), held("s", "seller_staff"));
    list.mockResolvedValue(team(both, you));
    setRole.mockRejectedValueOnce(refused(409, "stale_version"));
    inClash.mockReturnValue(held("a", "seller_admin", "active", 5));
    open();
    await press(await screen.findByRole("button", { name: "Change role: Zawadi" }));
    await choose(/^Staff/);
    await press(await inDialog("Save"));
    expect(await screen.findByText("Someone else changed this role")).toBeTruthy();
    await press(await inDialog("Reload and keep my choice"));
    await press(await inDialog("Save"));
    expect(setRole.mock.calls[1]?.[0]).toEqual({ kind: "drop", memberId: "a", version: 5 });
  });

  test("an old sign-in leads to a new one", async () => {
    setRole.mockRejectedValue(refused(403, "proof_needed"));
    open();
    await press(await screen.findByRole("button", { name: "Change role: Mary Akoth" }));
    await choose(/^Administrator/);
    await press(await inDialog("Save"));
    const way = await screen.findByRole("link", { name: "Sign in again" });
    expect(way.getAttribute("href")).toBe("/sign-in?next=%2Fteam");
  });
});

describe("removing", () => {
  test("says what happens to open work first, and starts on the choice that keeps them", async () => {
    open();
    await press(await screen.findByRole("button", { name: "Remove Mary Akoth" }));
    const box = within(await dialog());
    expect(box.getByText(/can no longer open Njeri Fabrics, from this moment/)).toBeTruthy();
    expect(box.getByText(/parcels go on as booked/)).toBeTruthy();
    expect(box.getByText(/The records keep what they did/)).toBeTruthy();
    await waitFor(() => expect(document.activeElement?.textContent).toBe("Keep in the team"));
    await press(box.getByRole("button", { name: "Remove" }));
    expect(remove.mock.calls[0]?.[0]).toEqual(mary.roles);
    expect(await screen.findByText("Mary Akoth is no longer in the team")).toBeTruthy();
  });

  test("the administrator's role goes first, so a refusal leaves everything as it was", () => {
    const roles = [held("s", "seller_staff"), held("a", "seller_admin"), held("r", "rider")];
    expect(removalOrder(roles).map(({ memberId }) => memberId)).toEqual(["a", "s", "r"]);
  });

  test("somebody who accepted in the same moment is not removed on old facts", async () => {
    remove.mockRejectedValue(refused(409, "stale_version"));
    open();
    await press(await screen.findByRole("button", { name: "Cancel invitation: Daniel Otieno" }));
    await press(await inDialog("Cancel the invitation"));
    expect(await screen.findByText("This was already changed")).toBeTruthy();
    expect(list.mock.calls.length).toBeGreaterThan(1);
  });
});

describe("the adapter", () => {
  const item = (id: string, user_id: string, role: string) => ({
    id,
    user_id,
    role,
    full_name: "Grace",
    phone: null,
    status: "active",
    version: 1,
    created_at: "2026-12-23T08:00:00Z",
  });

  test("makes one person of their roles", async () => {
    const members = vi.fn(async () => ({
      as_of: "2026-12-24T11:12:00Z",
      next_cursor: null,
      items: [
        item("a", "u1", "seller_admin"),
        item("b", "u2", "seller_staff"),
        item("c", "u1", "seller_staff"),
      ],
    }));
    const port = teamAdapter({ members } as unknown as ApiClient, "o1");
    const { members: people } = await port.list(null, new AbortController().signal);
    expect(people.map(({ personId, roles }) => [personId, roles.length])).toEqual([
      ["u1", 2],
      ["u2", 1],
    ]);
  });

  test("ends each role under its own key, and stops at the first refusal", async () => {
    const removeMember = vi
      .fn()
      .mockResolvedValueOnce({})
      .mockRejectedValueOnce(refused(409, "last_administrator"));
    const port = teamAdapter({ removeMember } as unknown as ApiClient, "o1");
    const roles = [held("a", "rider"), held("b", "seller_admin"), held("c", "seller_staff")];
    await expect(port.remove(roles, "key-1")).rejects.toThrow();
    expect(removeMember.mock.calls.map(([, id, , key]) => [id, key])).toEqual([
      ["a", "key-1-a"],
      ["b", "key-1-b"],
    ]);
  });
});

describe("while the answer is on its way", () => {
  const removeMary = async () => {
    open();
    await press(await screen.findByRole("button", { name: "Remove Mary Akoth" }));
    await press(await inDialog("Remove"));
  };

  test("nobody else can be asked about, so it is never taken for theirs", async () => {
    let answer: (value: unknown) => void = () => undefined;
    remove.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await removeMary();
    expect(await inDialog("Keep in the team")).toHaveProperty("disabled", true);
    fireEvent.keyDown(await dialog(), { key: "Escape" });
    expect(await dialog()).toBeTruthy();
    await act(async () => answer({}));
    expect(await screen.findByText("Mary Akoth is no longer in the team")).toBeTruthy();
  });

  test("and lost, asking again comes first and nothing promises that they stay", async () => {
    remove.mockRejectedValueOnce(lost());
    await removeMary();
    const again = await inDialog("Check again");
    const names = within(await dialog())
      .getAllByRole("button")
      .map((one) => one.textContent);
    expect(names).toEqual(["Check again", "Close"]);
    expect(again.className).toContain("ant-btn-primary");
    await waitFor(() => expect(document.activeElement).toBe(again));
    const reads = list.mock.calls.length;
    await press(await inDialog("Close"));
    expect(list.mock.calls.length).toBe(reads + 1);
  });
});

test("the button on an invitation says what it cancels", async () => {
  open();
  const cancel = await screen.findByRole("button", {
    name: "Cancel invitation: Daniel Otieno",
  });
  expect(cancel.textContent).toBe("Cancel invitation");
});

test.each(["en", "sw"] as const)(
  "in %s a button is called what it shows, for whoever says it aloud",
  async (language) => {
    open({}, language);
    await screen.findByText("Mary Akoth");
    const named = screen.getAllByRole("button").filter((one) => one.hasAttribute("aria-label"));
    expect(named.length).toBeGreaterThan(3);
    for (const one of named) expect(one.getAttribute("aria-label")).toContain(one.textContent);
  },
);
