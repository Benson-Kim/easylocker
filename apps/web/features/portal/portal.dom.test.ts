// @vitest-environment happy-dom
import { act, cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { createProxy } from "../../lib/bff/proxy";
import { proxySettings } from "../../lib/bff/settings";
import { button, press, setScreen, showPage, type } from "../../lib/testing/page";
import { newDraft } from "../booking/drafts";
import { deviceDrafts } from "../booking/draftStorage";
import { doorForm } from "../booking/testing";
import AnyPage from "../../app/(portal)/[page]/page";
import { BookPage } from "./BookPage";
import { HomePage } from "./HomePage";
import { OtherPage } from "./OtherPage";
import { OrganisationPage } from "./OrganisationPage";
import { announceSessionChange } from "../session/sessionChannel";
import { ParcelPage } from "./ParcelPage";
import { ParcelsPage } from "./ParcelsPage";
import { PayOnDeliveryPage } from "./PayOnDeliveryPage";
import { Portal } from "./Portal";
import { MyAccountPage } from "./MyAccountPage";
import { PasswordPage } from "./PasswordPage";
import { SignInPage } from "./SignInPage";
import { TeamPage } from "./TeamPage";
import { TillPage } from "./TillPage";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => router,
  usePathname: () => "/parcels",
  notFound: () => {
    throw new Error("404");
  },
}));

/**
 * The cookies the proxy sets, taken where it writes them: the pretend browser of these tests hides
 * Set-Cookie from scripts, as real ones do.
 */
const cookies = vi.hoisted(() => ({
  jar: "",
  organisation: "",
  written: [] as string[],
}));
vi.mock("../../lib/bff/sessionCookie", async (original) => {
  const real = await original<typeof import("../../lib/bff/sessionCookie")>();
  const kept = new Map<string, string>();
  const written = (cookie: string) => {
    const [pair = ""] = cookie.split(";");
    const [name = ""] = pair.split("=");
    if (/Max-Age=0/.test(cookie)) kept.delete(name);
    else kept.set(name, pair);
    cookies.written.push(cookie);
    cookies.organisation = kept.get(real.ORGANISATION_COOKIE) ?? "";
    if (name === real.SESSION_COOKIE) cookies.jar = kept.get(name) ?? "";
    return cookie;
  };
  return {
    ...real,
    startedSession: (...args: Parameters<typeof real.startedSession>) =>
      written(real.startedSession(...args)),
    get endedSession() {
      return written(real.endedSession);
    },
    keptOrganisation: (id: string) => written(real.keptOrganisation(id)),
    get noOrganisation() {
      return written(real.noOrganisation);
    },
  };
});

const TOKEN = "s".repeat(43);
const ORIGIN = "https://web.example";
const seller = { id: "11111111-1111-4111-8111-111111111111", name: "Njeri Fabrics" };
const other = { id: "22222222-2222-4222-8222-222222222222", name: "Umoja Cooperative" };
const everything = ["parcels.read", "parcels.book", "seller_money.read"];

interface Server {
  active: string | null;
  signedIn: boolean;
  permissions: string[];
  status: string;
  organisations: { id: string; name: string }[];
  till: { version: number; number: string | null; needsProof: boolean };
  invitations: { id: string; organisation_id: string; organisation_name: string; role: string }[];
  password: string;
}
let server: Server;
let answers: Response[];

const json = (status: number, body: object) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "X-Request-Id": "req-1" },
  });
const problem = (status: number, code: string) =>
  json(status, { error: { code, message: code, reference: "E7K4MQ29" } });

function sessionView() {
  return {
    as_of: new Date().toISOString(),
    expires_at: "2027-01-24T00:00:00Z",
    person: {
      id: "person-1",
      full_name: "Grace Njeri",
      email: "grace@example.com",
      phone: null,
      has_password: true,
    },
    active_organisation_id: server.active,
    organisations: server.organisations.map((one) => ({
      ...one,
      kind: "seller",
      status: server.status,
      roles: ["seller_admin"],
    })),
    invitations: server.invitations,
    permissions: server.permissions,
  };
}

/** The API, as far as these pages need it. It checks the token the proxy sends. */
const api = vi.fn<typeof fetch>(async (input, init) => {
  const { pathname } = new URL(String(input));
  const headers = new Headers(init?.headers);
  if (pathname === "/sign-in/password") {
    server.signedIn = true;
    return json(200, { sign_in_id: "x", token: TOKEN, expires_at: "2027-01-24T00:00:00Z" });
  }
  if (!server.signedIn || headers.get("Authorization") !== `Bearer ${TOKEN}`) {
    return problem(401, "unauthenticated");
  }
  if (pathname === "/session") return json(200, sessionView());
  if (pathname === "/session/organisation") {
    server.active = (JSON.parse(String(init?.body)) as { organisation_id: string }).organisation_id;
    return json(200, sessionView());
  }
  if (pathname.startsWith("/invitations/")) {
    const [invited] = server.invitations;
    server.invitations = [];
    if (pathname.endsWith("/accept") && invited) {
      server.organisations = [
        ...server.organisations,
        { id: invited.organisation_id, name: invited.organisation_name },
      ];
    }
    return json(200, {});
  }
  if (pathname === "/account/password-sign-in") {
    const sent = JSON.parse(String(init?.body)) as { current_password: string };
    if (sent.current_password !== server.password) return problem(401, "sign_in_failed");
    server.signedIn = false;
    return json(200, { sign_ins_ended: 3 });
  }
  if (pathname === "/session/sign-out" || pathname === "/session/sign-out-everywhere") {
    server.signedIn = false;
    return json(200, {});
  }
  if (pathname === "/organisations" && init?.method === "POST") {
    server.organisations = [seller];
    return json(201, { id: seller.id, status: "pending" });
  }
  if (pathname === "/refused-goods") {
    return json(200, { as_of: new Date().toISOString(), list_version: 1, categories: ["CASH"] });
  }
  if (pathname === `/parcels/${parcelId}`) return json(200, parcelView);
  if (pathname === "/pay-on-delivery/till") {
    if (init?.method === "PUT") {
      if (server.till.needsProof) return problem(403, "proof_needed");
      const sent = JSON.parse(String(init.body)) as { version: number; till: string };
      server.till = { ...server.till, version: sent.version + 1, number: sent.till };
    }
    return json(200, tillView());
  }
  if (pathname === `/pay-on-delivery/${parcelId}/confirm`) {
    paymentView.status = "CONFIRMED";
    paymentView.version = 3;
    paymentView.confirmed_at = new Date().toISOString();
    return json(200, { ...paymentView, as_of: new Date().toISOString() });
  }
  if (pathname === "/pay-on-delivery") {
    const wanted = new URL(String(input)).searchParams.getAll("status");
    const items = wanted.includes(paymentView.status) ? [paymentView] : [];
    return json(200, { as_of: new Date().toISOString(), items, next_cursor: null });
  }
  if (pathname === "/collection-address") return problem(404, "not_found");
  return json(200, { as_of: new Date().toISOString(), items: [], next_cursor: null });
});

const parcelId = "33333333-3333-4333-8333-333333333333";
const tillView = () => ({
  as_of: new Date().toISOString(),
  version: server.till.version,
  till: server.till.number,
  pay_on_delivery_available: server.till.number !== null,
  changed_at: null,
});
const claimedPayment = {
  parcel_id: parcelId,
  version: 2,
  status: "CLAIMED_PAID",
  tracking_number: "4820552819063",
  parcel_status: "AT_POINT",
  recipient_name: "Peter Kiprono",
  amount: "3500.00",
  currency: "KES",
  payee_till: "000012",
  created_at: "2026-12-22T07:00:00Z",
  claimed_at: "2026-12-24T11:02:00Z",
  recipient_told_at: null,
  confirmed_at: null as string | null,
  confirmed_by: "person-1",
};
let paymentView = { ...claimedPayment };
const parcelView = {
  id: parcelId,
  version: 1,
  as_of: "2026-12-24T11:12:00Z",
  created_at: "2026-12-22T07:00:00Z",
  tracking_number: "4821709355128",
  status: "DELIVERED",
  service: "NEXT_DAY",
  recipient: { name: "Achieng Odhiambo", phone: "+254712000111", email: null },
  destination: {
    kind: "DOOR",
    name: "House 14",
    address: { id: "a", text: "House 14", landmark: null, area: "Eldoret" },
    location: null,
  },
  size: { length_mm: 300, width_mm: 200, height_mm: 100, weight_g: 2000 },
  contents: "Two dresses",
  is_discreet: true,
  declared_value: "2400.00",
  pay_on_delivery: "2400.00",
  pay_on_delivery_status: "CONFIRMED",
  deadline_paused_since: null,
  price: { currency: "KES", total: "250.00", lines: [] },
  handoffs: [],
  has_earlier_handoffs: false,
  pickup_deadline: null,
  failed_attempts: 0,
  cancel_reason: null,
  cancel_note: null,
  can_cancel: false,
  can_request_return: false,
  contents_check_required: false,
  drop_off_location_id: null,
  pickup_area: null,
};

const proxy = createProxy({
  fetch: api,
  settings: () => proxySettings({ API_BASE_URL: "http://api.test", WEB_ORIGIN: ORIGIN }),
  newRequestId: () => "req-1",
  log: () => undefined,
});

/** A browser: it keeps the cookie, sends it back, and never shows it to a script. */
async function browserFetch(path: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  const request = new Request(`${ORIGIN}${String(path)}`, init);
  request.headers.set("Origin", ORIGIN);
  const jar = [cookies.jar, cookies.organisation].filter(Boolean).join("; ");
  if (jar) request.headers.set("Cookie", jar);
  const answer = await proxy(request);
  answers.push(answer.clone());
  return answer;
}

const open = (page: ReturnType<typeof createElement>) =>
  showPage(createElement(Portal, null, page));
const parcels = () => createElement(ParcelsPage);
const drafts = () =>
  deviceDrafts(
    () => window.localStorage,
    window,
    () => Date.now(),
  );
let made = 0;
const saveDraft = (organisationId: string) =>
  drafts().save(
    { personId: "person-1", organisationId },
    newDraft(() => `stored-draft-${(made += 1)}`, Date.now(), doorForm),
  );

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.clear();
  paymentView = { ...claimedPayment };
  server = {
    active: seller.id,
    signedIn: true,
    permissions: everything,
    status: "active",
    organisations: [seller, other],
    till: { version: 1, number: "000012", needsProof: false },
    invitations: [],
    password: "old password here",
  };
  answers = [];
  cookies.jar = `__Host-session=${TOKEN}`;
  cookies.organisation = "";
  vi.stubGlobal("fetch", browserFetch);
  setScreen("wide");
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("the session", () => {
  test("fills the menu from its permissions and names the organisation", async () => {
    open(parcels());
    expect(await screen.findByRole("heading", { name: "No parcels yet" })).toBeTruthy();
    const menus = screen.getAllByRole("navigation", { name: "Main menu" });
    const names = menus.map((menu) =>
      within(menu)
        .getAllByRole("link")
        .map((link) => link.textContent),
    );
    const all = ["Home", "Parcels", "Book", "Drafts", "My account"];
    expect(names).toEqual([all, all.slice(0, 3)]);
    expect(button(/Njeri Fabrics/)).toBeTruthy();
    expect(screen.getByText("Grace Njeri")).toBeTruthy();
  });

  test("a page without permission is refused before it asks for anything", async () => {
    server.permissions = ["parcels.read"];
    open(createElement(TeamPage));
    expect(await screen.findByText("You cannot open Team")).toBeTruthy();
    cleanup();
    open(createElement(BookPage, { draftId: null }));
    expect(await screen.findByText("You cannot open Book")).toBeTruthy();
  });

  test("a seller lands on their home, and anyone else on their first page", async () => {
    open(createElement(HomePage));
    expect(await screen.findByText("Get ready to send")).toBeTruthy();
    cleanup();
    server.permissions = ["parcels.read"];
    open(createElement(HomePage));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/parcels"));
  });

  test("a link to a group of parcels asks for that group only", async () => {
    open(createElement(ParcelsPage, { view: "waiting" }));
    await screen.findByRole("heading", { name: "Parcels" });
    const asked = api.mock.calls
      .map(([input]) => String(input))
      .filter((url) => /parcels/.test(url));
    expect(asked.length).toBeGreaterThan(0);
    for (const url of asked) {
      expect(new URL(url).searchParams.getAll("status")).toEqual(["AT_POINT", "IN_LOCKER"]);
    }
  });

  test("a page about money that nothing stands behind has no address", async () => {
    await expect(AnyPage({ params: Promise.resolve({ page: "money" }) })).rejects.toThrow("404");
    await expect(AnyPage({ params: Promise.resolve({ page: "claims" }) })).resolves.toBeTruthy();
  });

  test("a page without a route in the API says so, and never shows sample data", async () => {
    server.permissions = [...everything, "notifications.read"];
    open(createElement(OtherPage, { page: "notifications" }));
    expect(await screen.findByText("Notifications is not ready yet")).toBeTruthy();
    cleanup();
    open(createElement(ParcelPage, { parcelId, hasBuyerPages: true }));
    expect(await screen.findByText("Achieng Odhiambo")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Book another like this" })).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Report a problem" })).toBeNull();
  });

  test.each([
    ["pending", /waiting for approval/],
    ["suspended", /is suspended/],
  ])("a %s seller is told instead of being given the form", async (status, reason) => {
    server.status = status;
    open(createElement(BookPage, { draftId: null }));
    expect(await screen.findByText(reason)).toBeTruthy();
    expect(screen.queryByLabelText("Recipient’s name")).toBeNull();
  });

  test("another booking like an older one starts filled in, and sends nothing", async () => {
    open(createElement(BookPage, { draftId: null, likeParcelId: parcelId }));
    const name = await screen.findByLabelText<HTMLInputElement>("Recipient’s name");
    expect(name.value).toBe("Achieng Odhiambo");
    expect(screen.getByLabelText<HTMLInputElement>("Address").value).toBe("House 14");
    const amount = await screen.findByLabelText<HTMLInputElement>(/Amount the recipient pays you/);
    expect(amount.value).toBe("2400");
    expect(api.mock.calls.every(([, init]) => (init?.method ?? "GET") === "GET")).toBe(true);
  });

  test("changing organisation asks the server and starts the pages again", async () => {
    open(parcels());
    await press(await screen.findByRole("button", { name: /Njeri Fabrics/ }));
    await press(await screen.findByRole("button", { name: /Umoja Cooperative/ }));
    await waitFor(() => expect(button(/Umoja Cooperative/)).toBeTruthy());
    expect(server.active).toBe(other.id);
  });

  test("nobody signed in leads to the sign-in page", async () => {
    server.signedIn = false;
    open(parcels());
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/sign-in?next=%2Fparcels"));
    expect(cookies.jar).toBe("");
  });

  test("signing in again leads back to the same draft or group, not only the same page", async () => {
    server.signedIn = false;
    window.history.replaceState(null, "", "?show=attention");
    open(parcels());
    await waitFor(() =>
      expect(router.replace).toHaveBeenCalledWith("/sign-in?next=%2Fparcels%3Fshow%3Dattention"),
    );
    window.history.replaceState(null, "", window.location.pathname);
  });

  test("a person in no organisation is told what to do", async () => {
    Object.assign(server, { active: null, organisations: [], permissions: [] });
    open(parcels());
    expect(await screen.findByText("You are not in an organisation yet")).toBeTruthy();
    expect(button("Sign out")).toBeTruthy();
  });

  test("a person in no organisation registers as a seller and then works for it", async () => {
    Object.assign(server, { active: null, organisations: [], status: "pending" });
    open(createElement(HomePage));
    await press(await screen.findByRole("button", { name: "Register as a seller" }));
    await press(button("Next: your details"));
    type("Full name, as on your ID", "Grace Njeri");
    type("Phone number", "0712 000 111");
    await press(button("Register"));
    expect(await screen.findByText("Get ready to send")).toBeTruthy();
    expect(server.active).toBe(seller.id);
    const [sent] = api.mock.calls.filter(([input]) => String(input).endsWith("/organisations"));
    expect(JSON.parse(String(sent?.[1]?.body))).toMatchObject({
      legal_type: "individual",
      name: "Grace Njeri",
      country: "KE",
      tax_id: null,
    });
    expect(new Headers(sent?.[1]?.headers).get("Idempotency-Key")).toBeTruthy();
  });

  test("with none chosen the person chooses one", async () => {
    Object.assign(server, { active: null });
    open(parcels());
    await press(await screen.findByRole("button", { name: seller.name }));
    expect(await screen.findByRole("heading", { name: "No parcels yet" })).toBeTruthy();
  });
});

describe("invitations", () => {
  const invitation = {
    id: "44444444-4444-4444-8444-444444444444",
    organisation_id: other.id,
    organisation_name: other.name,
    role: "seller_staff",
  };

  test("somebody in no organisation accepts and then works there", async () => {
    server = { ...server, active: null, organisations: [], invitations: [invitation] };
    open(parcels());
    await press(
      await screen.findByRole("button", { name: `Accept the invitation from ${other.name}` }),
    );
    expect(await screen.findByRole("heading", { name: "No parcels yet" })).toBeTruthy();
    expect(server.active).toBe(other.id);
  });

  test("somebody who already works elsewhere hears of it at home and stays where they are", async () => {
    server = { ...server, organisations: [seller], invitations: [invitation] };
    open(createElement(HomePage));
    expect(await screen.findByText(`${other.name} has invited you`)).toBeTruthy();
    cleanup();
    open(createElement(MyAccountPage));
    await press(
      await screen.findByRole("button", { name: `Accept the invitation from ${other.name}` }),
    );
    expect(await screen.findByText(`You now work with ${other.name}`)).toBeTruthy();
    expect(server.active).toBe(seller.id);
  });
});

describe("the password", () => {
  const change = async (current: string) => {
    open(createElement(PasswordPage));
    await screen.findByLabelText("Password now");
    type("Password now", current);
    type("New password", "four short words here");
    await press(button("Save the new password"));
  };

  test("a wrong one neither signs the person out nor leaves the page", async () => {
    await change("not it");
    expect(await screen.findByText(/^This is not your password now/)).toBeTruthy();
    expect(cookies.jar).not.toBe("");
    expect(router.replace).not.toHaveBeenCalled();
  });

  test("changing it ends the session here and keeps the drafts of the person", async () => {
    saveDraft(seller.id);
    await change("old password here");
    expect(await screen.findByText("You are signed out everywhere")).toBeTruthy();
    expect(cookies.jar).toBe("");
    expect(drafts().holdings("person-1").drafts).toBe(1);
  });
});

test("signing out everywhere clears this device and leads to signing in", async () => {
  saveDraft(seller.id);
  open(createElement(MyAccountPage));
  await press(await screen.findByRole("button", { name: "Sign out everywhere" }));
  await press(await screen.findByRole("button", { name: "Sign out everywhere and delete" }));
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/sign-in"));
  expect(cookies.jar).toBe("");
  expect(drafts().holdings("person-1").drafts).toBe(0);
});

describe("signing out", () => {
  test("warns about drafts of every organisation, then removes them all", async () => {
    saveDraft(seller.id);
    saveDraft(other.id);
    const half = newDraft(() => `half-${(made += 1)}`, Date.now(), doorForm);
    drafts().keepUnfinished(
      { personId: "person-1", organisationId: seller.id },
      { draft: half, step: "parcel", changedAt: Date.now() },
    );
    open(parcels());
    expect(await screen.findByText("Achieng Odhiambo")).toBeTruthy();
    await press(button("Sign out"));
    await press(await screen.findByRole("button", { name: "Sign out and delete them" }));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/sign-in"));
    expect(window.localStorage.length).toBe(0);
    expect(cookies.jar).toBe("");
  });

  test("a failure leaves the person signed in, with their drafts, and says so", async () => {
    open(parcels());
    await screen.findByRole("heading", { name: "No parcels yet" });
    vi.stubGlobal("fetch", () => Promise.reject(new TypeError("down")));
    await press(button("Sign out"));
    expect(await screen.findByText("We could not sign you out")).toBeTruthy();
    expect(router.replace).not.toHaveBeenCalled();
  });
});

const unfinished = () => drafts().unfinished({ personId: "person-1", organisationId: seller.id });

test("what was typed is offered again after the page was closed, and is no draft", async () => {
  const book = () => open(createElement(BookPage, { draftId: null }));
  book();
  await screen.findByLabelText("Recipient’s name");
  type("Recipient’s name", "Wanjiru");
  const { key } = unfinished()?.draft ?? {};
  cleanup();
  book();
  expect(
    await screen.findByRole("heading", { name: "Go on with the parcel for Wanjiru?" }),
  ).toBeTruthy();
  expect(drafts().list({ personId: "person-1", organisationId: seller.id })).toEqual([]);
  expect(screen.queryByText(/not sent/i)).toBeNull();
  await press(button("Go on with it"));
  expect((await screen.findByLabelText<HTMLInputElement>("Recipient’s name")).value).toBe(
    "Wanjiru",
  );
  expect(unfinished()?.draft.key).toBe(key);
  cleanup();
  book();
  await press(await screen.findByRole("button", { name: "Start again" }));
  expect((await screen.findByLabelText<HTMLInputElement>("Recipient’s name")).value).toBe("");
  expect(unfinished()).toBeNull();
});

test("a page closed after Confirm opens on that attempt, not on a form to send again", async () => {
  const owner = { personId: "person-1", organisationId: seller.id };
  const typed = newDraft(() => `sent-${(made += 1)}`, Date.now(), doorForm);
  drafts().keepUnfinished(owner, { draft: typed, step: "review", changedAt: Date.now() });
  const request = {} as NonNullable<typeof typed.attempt>["request"];
  drafts().save(owner, {
    ...typed,
    attempt: { request, confirmedAt: Date.now() - 3 * 24 * 60 * 60_000 },
  });
  open(createElement(BookPage, { draftId: null }));
  expect(await screen.findByText("We do not know yet if this was booked")).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Confirm/ })).toBeNull();
});

describe("a phone that more than one person uses", () => {
  const grace = { personId: "person-1", organisationId: seller.id };
  const before = { personId: "person-0", organisationId: seller.id };
  const half = () => ({
    draft: newDraft(() => `half-${(made += 1)}`, Date.now(), doorForm),
    step: "parcel" as const,
    changedAt: Date.now(),
  });

  test("the next person sees nothing of the one before, whose drafts wait unseen", async () => {
    drafts().keepUnfinished(before, half());
    drafts().save(before, half().draft);
    window.localStorage.setItem(`collection-area:1:person-0:${seller.id}`, "Karen");
    open(createElement(BookPage, { draftId: null }));
    await screen.findByLabelText("Recipient’s name");
    expect(document.body.textContent).not.toMatch(/Achieng|Karen/);
    expect(screen.queryByText(/unfinished|started/)).toBeNull();
    await waitFor(() => expect(drafts().unfinished(before)).toBeNull());
    expect(drafts().list(before)).toHaveLength(1);
    expect(JSON.stringify({ ...window.localStorage })).not.toContain("Karen");
  });

  test("what is past its time goes before anyone signs in", async () => {
    const day = 24 * 60 * 60_000;
    drafts().keepUnfinished(before, { ...half(), changedAt: Date.now() - day });
    drafts().save(before, { ...half().draft, savedAt: Date.now() - 7 * day });
    expect(window.localStorage.length).toBe(2);
    showPage(createElement(SignInPage, { next: "/parcels" }));
    await waitFor(() => expect(window.localStorage.length).toBe(0));
  });

  test("when the server is out of reach they are still signed in, and can clear the phone", async () => {
    drafts().save(grace, half().draft);
    drafts().keepUnfinished(grace, half());
    open(parcels());
    await screen.findByText("Achieng Odhiambo");
    vi.stubGlobal("fetch", () => Promise.reject(new TypeError("down")));
    await press(button("Sign out"));
    expect(screen.getByText("The booking you have not finished is deleted too.")).toBeTruthy();
    await press(await screen.findByRole("button", { name: "Sign out and delete it" }));
    expect(await screen.findByText(/You are still signed in\. Check your network/)).toBeTruthy();
    expect(drafts().list(grace)).toHaveLength(1);
    await press(button("Delete what is saved on this device"));
    const dialog = within(
      await screen.findByRole("dialog", { name: "Delete what is saved on this device?" }),
    );
    expect(dialog.getByText("1 draft that was never sent is deleted.")).toBeTruthy();
    expect(dialog.getByText("The booking you have not finished is deleted.")).toBeTruthy();
    expect(drafts().list(grace)).toHaveLength(1);
    await press(dialog.getByRole("button", { name: "Delete it" }));
    expect(window.localStorage.length).toBe(0);
    expect(await screen.findByText(/is deleted\. You are still signed in/)).toBeTruthy();
    expect(cookies.jar).not.toBe("");
  });

  test("signing out with only unfinished work asks first", async () => {
    drafts().keepUnfinished(grace, half());
    open(parcels());
    await screen.findByRole("heading", { name: "No parcels yet" });
    await press(button("Sign out"));
    expect(await screen.findByText("Sign out and delete your unfinished booking?")).toBeTruthy();
    expect(server.signedIn).toBe(true);
    await press(button("Sign out and delete it"));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/sign-in"));
    expect(window.localStorage.length).toBe(0);
  });
});

test("what was typed is kept on the device when the session ends", async () => {
  open(createElement(BookPage, { draftId: null }));
  await screen.findByLabelText("Recipient’s name");
  type("Recipient’s name", "Half typed");
  await act(async () => {
    server.signedIn = false;
    new BroadcastChannel("session").postMessage("changed");
    await Promise.resolve();
  });
  await waitFor(() => expect(router.replace).toHaveBeenCalled());
  cleanup();
  expect(unfinished()?.draft.form.name).toBe("Half typed");
});

test("a session that cannot be checked for a moment takes nothing off the page", async () => {
  server.permissions = [...everything, "organisations.read", "organisations.update"];
  open(createElement(TillPage));
  await screen.findByText("000012");
  type("New till number", "111111");
  api.mockResolvedValueOnce(problem(503, "unavailable"));
  await act(async () => {
    new BroadcastChannel("session").postMessage("changed");
    await Promise.resolve();
  });
  await waitFor(() => expect(answers.at(-1)?.status).toBe(503));
  await act(async () => Promise.resolve());
  expect(screen.getByLabelText<HTMLInputElement>("New till number").value).toBe("111111");
});

test("no script on the page can read the session token", async () => {
  Object.assign(server, { signedIn: false });
  cookies.jar = "";
  showPage(createElement(SignInPage, { next: "/parcels" }));
  await press(screen.getByRole("radio", { name: "Email and password" }));
  type("Email", "a@example.com");
  type("Password", "right secret");
  await press(button("Sign in"));
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/parcels"));
  expect(cookies.jar).toContain(TOKEN);
  expect(cookies.written.at(-1)).toContain("HttpOnly");
  cleanup();
  open(parcels());
  await screen.findByRole("heading", { name: "No parcels yet" });

  const readable = [
    ...(await Promise.all(answers.map((answer) => answer.text()))),
    ...answers.flatMap((answer) =>
      [...answer.headers].filter(([name]) => name !== "set-cookie").map(([, value]) => value),
    ),
    document.cookie,
    document.documentElement.outerHTML,
    JSON.stringify({ ...window.localStorage }),
    JSON.stringify({ ...window.sessionStorage }),
  ];
  expect(window.localStorage.getItem("sign-in-method:1")).toBe("password");
  expect(answers.length).toBeGreaterThan(2);
  for (const text of readable) expect(text).not.toContain(TOKEN);
});

describe("pay on delivery", () => {
  const staff = [...everything, "pay_on_delivery.answer"];
  const administrator = [...staff, "organisations.update", "organisations.read"];
  const sentTo = (method: string, path: string) =>
    api.mock.calls.filter(
      ([input, init]) => init?.method === method && new URL(String(input)).pathname === path,
    );

  test("an answer goes through the proxy once, with a key, and comes back as this person's", async () => {
    server.permissions = staff;
    open(createElement(PayOnDeliveryPage));
    await press(await screen.findByRole("button", { name: /^Money received: Peter/ }));
    await press(await screen.findByRole("button", { name: "Yes, I have the money" }));
    expect(await screen.findByText(/^You confirmed it today/)).toBeTruthy();
    const sent = sentTo("POST", `/pay-on-delivery/${parcelId}/confirm`);
    expect(sent).toHaveLength(1);
    expect(JSON.parse(String(sent[0]?.[1]?.body))).toEqual({ version: 2 });
    expect(new Headers(sent[0]?.[1]?.headers).get("Idempotency-Key")).toBeTruthy();
  });

  test("without the permission it is neither shown nor asked for", async () => {
    server.permissions = everything;
    open(createElement(PayOnDeliveryPage));
    expect(await screen.findByText("You cannot open Pay on delivery")).toBeTruthy();
    expect(sentTo("GET", "/pay-on-delivery")).toEqual([]);
  });

  test("staff can answer, and see neither the till's form nor the whole number", async () => {
    server.permissions = staff;
    open(createElement(PayOnDeliveryPage));
    await press(await screen.findByRole("button", { name: /^Money received: Peter/ }));
    expect(await screen.findByText(/your till ending in 12/)).toBeTruthy();
    expect(document.body.textContent).not.toContain("000012");
    cleanup();
    for (const page of [TillPage, OrganisationPage]) {
      open(createElement(page));
      expect(await screen.findByText("You cannot open Organisation")).toBeTruthy();
      cleanup();
    }
    expect(sentTo("GET", "/pay-on-delivery/till")).toEqual([]);
  });

  test("an old sign-in leads to sign-in and back to the till, which stays off the device", async () => {
    server.permissions = administrator;
    server.till.needsProof = true;
    open(createElement(TillPage));
    await screen.findByText("000012");
    type("New till number", "111111");
    await press(button("Save the till"));
    await press(await screen.findByRole("button", { name: "Yes, use 111111" }));
    const way = await screen.findByRole("link", { name: "Sign in again" });
    expect(way.getAttribute("href")).toBe("/sign-in?next=%2Forganisation%2Ftill");
    // Only being signed out ends the session here. This refusal does not.
    expect(router.replace).not.toHaveBeenCalled();
    expect(JSON.stringify({ ...window.localStorage })).not.toMatch(/111111|000012/);
    expect(JSON.stringify({ ...window.sessionStorage })).not.toMatch(/111111|000012/);
  });

  test("booking follows the server: with no till it asks for one, with one it takes an amount", async () => {
    server.permissions = administrator;
    server.till.number = null;
    open(createElement(BookPage, { draftId: null }));
    expect(await screen.findByText("Set your till first")).toBeTruthy();
    expect(screen.queryByLabelText("Amount the recipient pays you, if any")).toBeNull();
    cleanup();
    server.till.number = "000012";
    open(createElement(BookPage, { draftId: null }));
    expect(await screen.findByLabelText("Amount the recipient pays you, if any")).toBeTruthy();
    await waitFor(() => expect(sentTo("GET", "/pay-on-delivery/till").length).toBeGreaterThan(2));
    expect(screen.queryByText("Set your till first")).toBeNull();
  });

  test("a draft's amount is shown in the list only when it can be collected", async () => {
    const owner = { personId: "person-1", organisationId: seller.id };
    const form = { ...doorForm, payOnDelivery: "500" };
    drafts().save(
      owner,
      newDraft(() => `stored-draft-${(made += 1)}`, Date.now(), form),
    );
    server.till.number = null;
    open(parcels());
    await screen.findByText("Achieng Odhiambo");
    await waitFor(() => expect(screen.queryByText(/KES.500/)).toBeNull());
    cleanup();
    server.till.number = "000012";
    open(parcels());
    expect(await screen.findByText(/KES.500/)).toBeTruthy();
  });
});

describe("another tab opened another organisation", () => {
  /** What the other tab does: it asks through the same browser, then tells the tabs. */
  const switchElsewhere = async (id: string, tells = true) => {
    await browserFetch("/api/session/organisation", {
      method: "PUT",
      headers: { "Content-Type": "application/json", "Idempotency-Key": "other-tab-key-0001" },
      body: JSON.stringify({ organisation_id: id }),
    });
    api.mockClear();
    if (tells) await act(async () => announceSessionChange());
  };
  const tillWrites = () =>
    api.mock.calls.filter(
      ([input, init]) => String(input).endsWith("/till") && init?.method === "PUT",
    );
  const keyOf = (call: (typeof api.mock.calls)[number] | undefined) =>
    new Headers(call?.[1]?.headers).get("Idempotency-Key");
  const YES = "Yes, use 600600";
  const typeTill = async () => {
    open(createElement(TillPage));
    await screen.findByLabelText("New till number");
    type("New till number", "600600");
    await press(button("Save the till"));
    await screen.findByRole("button", { name: YES });
  };

  beforeEach(() => {
    server.permissions = [...everything, "organisations.read", "organisations.update"];
  });

  test("nothing is written, the typed words stay, and the way back sends them", async () => {
    await typeTill();
    await switchElsewhere(other.id, false);
    await press(button(YES));
    const dialog = await screen.findByRole("dialog", { name: "This page is for Njeri Fabrics" });
    expect(dialog.textContent).toContain("Umoja Cooperative is open now");
    expect(tillWrites()).toEqual([]);
    expect(server.till.number).toBe("000012");

    await press(within(dialog).getByRole("button", { name: "Go back to Njeri Fabrics" }));
    await waitFor(() => expect(screen.queryByText("This page is for Njeri Fabrics")).toBeNull());
    expect(server.active).toBe(seller.id);
    expect(screen.getByLabelText<HTMLInputElement>("New till number").value).toBe("600600");
    await press(button(YES));
    await waitFor(() => expect(server.till.number).toBe("600600"));
    expect(new Headers(tillWrites()[0]?.[1]?.headers).get("X-Expected-Organisation")).toBe(
      seller.id,
    );
  });

  test("the message comes as soon as the other tab says so", async () => {
    await typeTill();
    await switchElsewhere(other.id);
    expect(await screen.findByText("This page is for Njeri Fabrics")).toBeTruthy();
    expect(screen.getByLabelText<HTMLInputElement>("New till number").value).toBe("600600");
    expect(button(/Organisation: Njeri Fabrics/)).toBeTruthy();
  });

  test("opening the other one leaves this page and shows its own values", async () => {
    await typeTill();
    server.till = { version: 1, number: "777777", needsProof: false };
    await switchElsewhere(other.id);
    await press(await screen.findByRole("button", { name: "Open Umoja Cooperative" }));
    expect(await screen.findByText("777777")).toBeTruthy();
    expect(screen.queryByText("This page is for Njeri Fabrics")).toBeNull();
    expect(button(/Organisation: Umoja Cooperative/)).toBeTruthy();
  });

  test("a till is never read from the other organisation", async () => {
    open(createElement(ParcelsPage));
    await screen.findByRole("heading", { name: "No parcels yet" });
    await switchElsewhere(other.id, false);
    cleanup();
    server.organisations = [seller, other];
    const read = await browserFetch("/api/parcels", {
      headers: { "X-Expected-Organisation": seller.id },
    });
    expect(read.status).toBe(409);
    expect(api).not.toHaveBeenCalled();
  });

  test("a lost answer is asked about again under its first key after the way back", async () => {
    await typeTill();
    const real = api.getMockImplementation();
    if (!real) throw new Error("no server");
    let isLost = true;
    api.mockImplementation(async (input, init) => {
      const answer = await real(input, init);
      if (!isLost || init?.method !== "PUT" || !String(input).endsWith("/till")) return answer;
      isLost = false;
      throw new TypeError("no answer");
    });
    await press(button(YES));
    const again = await screen.findByRole("button", { name: "Check again" });
    const first = keyOf(tillWrites()[0]);
    await switchElsewhere(other.id, false);
    await press(again);
    await press(await screen.findByRole("button", { name: "Go back to Njeri Fabrics" }));
    await press(await screen.findByRole("button", { name: "Check again" }));
    await waitFor(() => expect(tillWrites()).toHaveLength(1));
    expect(keyOf(tillWrites()[0])).toBe(first);
    api.mockImplementation(real);
  });
});
