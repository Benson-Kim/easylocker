// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement, type ReactElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { forgetTyped } from "../../lib/kept/typed";
import { button, pageElement, press, setScreen, type } from "../../lib/testing/page";
import { samplePermissions } from "../demo/samplePermissions";
import { announceSessionChange } from "../session/sessionChannel";
import { OneProblemPage } from "./ProblemPages";
import { Portal } from "./Portal";
import { OneSettingPage } from "./SettingPages";
import { SignInPage } from "./SignInPage";

const router = { push: vi.fn(), replace: vi.fn() };
let path = "/problems/p";
vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => router,
  usePathname: () => path,
}));

const OPERATOR = "11111111-1111-4111-8111-111111111111";
const PROBLEM = "33333333-3333-4333-8333-333333333333";
const [ME, SOMEONE] = [
  "10000000-0000-4000-8000-000000000001",
  "20000000-0000-4000-8000-000000000002",
];
const as_of = "2026-12-24T08:00:00Z";
const REASON = "The recipient described the parcel.";

let server: {
  person: string | null;
  permissions: readonly string[];
  problem: Record<string, unknown>;
  setting: { version: number; value: number };
  needsProof: boolean;
  losesAnswer: boolean;
};
let sent: { path: string; key: string | null; body: unknown }[];

const answer = (status: number, body: object) => new Response(JSON.stringify(body), { status });
const refuse = (status: number, code: string) =>
  answer(status, { error: { code, message: code, reference: "E7K4MQ29", fields: [] } });

const fetched = vi.fn<typeof fetch>(async (input, init) => {
  const { pathname } = new URL(String(input), "https://web.example");
  const to = pathname.replace(/^\/api/, "");
  if (to === "/sign-in/password") return answer(200, { expires_at: "2027-01-01T00:00:00Z" });
  if (init?.method && init.method !== "GET") {
    const key = new Headers(init.headers).get("Idempotency-Key");
    sent.push({ path: to, key, body: JSON.parse(String(init.body)) });
    if (server.losesAnswer) throw new TypeError("network");
  }
  if (server.person === null) return refuse(401, "unauthenticated");
  if (to === "/session/sign-out") {
    server.person = null;
    return answer(200, {});
  }
  if (to === "/session") {
    return answer(200, {
      as_of,
      person: { id: server.person, full_name: "Lydia Chebet" },
      active_organisation_id: OPERATOR,
      organisations: [
        { id: OPERATOR, name: "Mfano", kind: "operator", status: "active", roles: ["support"] },
      ],
      invitations: [],
      permissions: server.permissions,
    });
  }
  if (to === `/custody-exceptions/${PROBLEM}/resolve`) return answer(200, server.problem);
  if (to === `/custody-exceptions/${PROBLEM}`) return answer(200, server.problem);
  if (to === "/settings/pickup.staffed_window_hours") {
    if (init?.method === "PUT") {
      if (server.needsProof) return refuse(403, "proof_needed");
      return answer(200, {});
    }
    return answer(200, {
      ...{ as_of, name: "pickup.staffed_window_hours", description: "d", kind: "whole_number" },
      ...{ minimum: 1, maximum: 720, source: "platform", allowed_scopes: ["platform", "location"] },
      ...{ in_use: true, ...server.setting },
    });
  }
  return answer(200, { as_of, items: [], next_cursor: null, pay_on_delivery_available: false });
});

async function show(page: ReactElement) {
  await act(async () => {
    render(pageElement(page));
    await Promise.resolve();
  });
}
const problemPage = () =>
  createElement(Portal, null, createElement(OneProblemPage, { problemId: PROBLEM }));
const settingPage = () =>
  createElement(
    Portal,
    null,
    createElement(OneSettingPage, { name: "pickup.staffed_window_hours", place: PROBLEM }),
  );

/** What the router does: the old page goes and the sign-in page comes, in the same tab. */
async function signInAs(person: string) {
  cleanup();
  await show(createElement(SignInPage, { next: "/problems/p" }));
  const isPromised = screen.queryByText("What you were typing is kept") !== null;
  server.person = person;
  cleanup();
  return isPromised;
}
const noteBox = () => screen.findByLabelText<HTMLTextAreaElement>("What made you sure?");
const inStorage = () => JSON.stringify({ ...sessionStorage, ...localStorage });

async function writeDecision(reason = REASON) {
  await show(problemPage());
  fireEvent.click(await screen.findByRole("radio", { name: /This record is right/ }));
  type("What made you sure?", reason);
}
async function decide() {
  await press(button("See what will happen"));
  const dialog = within(await screen.findByRole("dialog"));
  await press(dialog.getByRole("button", { name: "Let it count" }));
}

beforeEach(() => {
  setScreen("wide");
  vi.clearAllMocks();
  forgetTyped();
  sessionStorage.clear();
  localStorage.clear();
  path = "/problems/p";
  sent = [];
  server = {
    person: ME,
    permissions: samplePermissions.support,
    problem: {
      ...{ as_of, id: PROBLEM, version: 4, kind: "bad_grant", status: "in_review" },
      ...{ parcel_id: null, device_id: null, first_missing: null, last_missing: null },
      ...{ detail: null, reviewer_id: ME, ruling: null, resolution: null, resolved_by: null },
      ...{
        resolved_at: null,
        created_at: as_of,
        due_at: null,
        person_id: null,
        notes: [],
        events: [],
        holders: [],
      },
    },
    setting: { version: 2, value: 48 },
    needsProof: false,
    losesAnswer: false,
  };
  vi.stubGlobal("fetch", fetched);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("a session that ends in the middle of a decision", () => {
  test("leads back to the same step with the text still there", async () => {
    await writeDecision();
    server.person = null;
    await decide();
    await waitFor(() => expect(router.replace).toHaveBeenCalled());
    expect(await signInAs(ME)).toBe(true);
    await show(problemPage());
    expect((await noteBox()).value).toBe(REASON);
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /record is right/ }).checked).toBe(
      true,
    );
    expect(screen.getByText("You are signed in again")).toBeTruthy();
    expect(inStorage()).not.toContain(REASON);
    await decide();
    expect(sent.at(-1)?.body).toMatchObject({ version: 4, resolution: REASON });
  });

  test("another person who signs in there finds nothing of it", async () => {
    await writeDecision();
    server.person = null;
    await decide();
    await signInAs(SOMEONE);
    await show(problemPage());
    expect((await noteBox()).value).toBe("");
    expect(document.body.textContent).not.toContain(REASON);
    expect(screen.queryByText("You are signed in again")).toBeNull();
    expect(inStorage()).not.toContain(REASON);
    await signInAs(ME);
    await show(problemPage());
    expect((await noteBox()).value).toBe("");
  });

  test("a colleague decided meanwhile: that comes first, and the text is not lost", async () => {
    await writeDecision();
    server.person = null;
    await decide();
    await signInAs(ME);
    server.problem = {
      ...server.problem,
      ...{ version: 5, status: "resolved", ruling: "rejected", resolution: "Not theirs." },
      ...{ resolved_by: SOMEONE, resolved_at: as_of },
    };
    await show(problemPage());
    expect(await screen.findByText("This changed while you were away")).toBeTruthy();
    expect(screen.getByText("Not theirs.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
    expect(screen.getByText("You had written:")).toBeTruthy();
    expect(screen.getByText(REASON)).toBeTruthy();
    expect(sent).toHaveLength(1);
  });

  test.each([
    [4, "It has not happened so far"],
    [5, "The record changed after you asked"],
  ])(
    "an answer that was lost before that is looked up first: version %i",
    async (version, said) => {
      await writeDecision();
      server.losesAnswer = true;
      await decide();
      server.person = null;
      server.losesAnswer = false;
      await press(button("See what happened"));
      await signInAs(ME);
      server.problem = { ...server.problem, version };
      await show(problemPage());
      expect(await screen.findByText(said)).toBeTruthy();
      expect(sent).toHaveLength(1);
      await decide();
      const [first, second] = sent;
      expect(second?.key === first?.key).toBe(version === 4);
    },
  );

  test("signing out on purpose leaves nothing, also from another tab", async () => {
    await writeDecision();
    await press(button("Sign out"));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/sign-in"));
    expect(await signInAs(ME)).toBe(false);
    await show(problemPage());
    expect((await noteBox()).value).toBe("");

    type("What made you sure?", REASON);
    server.person = null;
    await act(async () => {
      announceSessionChange("signedOut");
      await new Promise((resolve) => setTimeout(resolve, 20));
    });
    expect(await signInAs(ME)).toBe(false);
  });

  test("a phone number in the text comes back and was in no storage", async () => {
    const withNumber = "Call them on 0712 345 678 first.";
    await writeDecision(withNumber);
    server.person = null;
    await act(async () => {
      announceSessionChange();
      await new Promise((resolve) => setTimeout(resolve, 20));
    });
    cleanup();
    await show(createElement(SignInPage, { next: "/problems/p" }));
    expect(inStorage()).not.toMatch(/712|345/);
    server.person = ME;
    cleanup();
    await show(problemPage());
    expect((await noteBox()).value).toBe(withNumber);
  });
});

test("a fresh sign-in for a setting leads back to the place it is for, and asks for the second typing again", async () => {
  path = "/settings/pickup.staffed_window_hours";
  window.history.replaceState(null, "", `${path}?place=${PROBLEM}`);
  server.permissions = samplePermissions.operations;
  server.needsProof = true;
  await show(settingPage());
  await screen.findByText(
    "Save the new value".replace("Save the new value", "See what will happen"),
  );
  type(/^New value/, "500");
  type(/^If .* is right, type it again/, "500");
  await press(button("See what will happen"));
  const dialog = within(await screen.findByRole("dialog"));
  await press(dialog.getByRole("button", { name: "Save the new value" }));
  const link = dialog.getByRole("link", { name: "Sign in again" });
  expect(link.getAttribute("href")).toBe(
    `/sign-in?${new URLSearchParams({ next: `${path}?place=${PROBLEM}` })}`,
  );
  await signInAs(ME);
  server.needsProof = false;
  await show(settingPage());
  await screen.findByText("You are signed in again");
  expect(screen.getByLabelText<HTMLInputElement>(/^New value/).value).toBe("500");
  expect(screen.getByLabelText<HTMLInputElement>(/type it again/).value).toBe("");
  window.history.replaceState(null, "", "/");
});
