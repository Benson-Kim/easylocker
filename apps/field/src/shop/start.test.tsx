// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { MARY, placeServer, ROSE, SHOP } from "../../preview/sample/shop";
import { NOW } from "../../preview/sample/work";
import { sampleWorld } from "../../preview/sample/world";
import { REGISTRATION, TestPhone } from "../offline/testing/phone";
import { says } from "../offline/testing/says";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const JANE = { id: "jane-1", full_name: "Jane Wambui" };

/** Answers as the real server does to people who work at a counter. */
function counterServer(worksHere = true) {
  const sent: { path: string; body: string }[] = [];
  const answers: Record<string, () => Response> = {
    "/sign-in/code-requests": () =>
      says("POST /sign-in/code-requests", { valid_for_seconds: 300 }, { status: 202 }),
    "/sign-in/code": () =>
      says("POST /sign-in/code", { token: "t", expires_at: "2027-02-01T00:00:00Z" }),
    "/session": () =>
      says("GET /session", {
        person: JANE,
        active_organisation_id: "o",
        organisations: [{ id: "o", name: SHOP.name, roles: ["point_staff"] }],
      }),
    "/devices": () => says("POST /devices", REGISTRATION, { status: 201 }),
  };
  const fetch = async (url: RequestInfo | URL, init?: RequestInit) => {
    const { pathname } = new URL(String(url));
    const { body } = init ?? {};
    const words = body instanceof Uint8Array ? new TextDecoder().decode(body) : "";
    sent.push({ path: pathname, body: words });
    if (!worksHere && pathname === `/locations/${SHOP.id}`) {
      return Response.json({ code: "not_found" }, { status: 404 });
    }
    return answers[pathname]?.() ?? placeServer(String(url));
  };
  return { sent, fetch };
}

async function signIn(app: ReturnType<typeof onScreen>) {
  await app.write("Your phone number", "0700 000 555");
  await app.press("Send me a code");
  await app.see("Type the code");
  await app.type("123456");
  await app.press("Check");
}

test("a new shop phone speaks for the place, not for the person who set it up", async () => {
  const world = await sampleWorld({ shop: [MARY] });
  const device = new TestPhone();
  device.clock.now = NOW;
  const { sent, fetch } = counterServer();
  const environment = {
    ...world.environment,
    keys: device.keys,
    signingKeys: device.signingKeys,
    marker: device.marker,
    openStore: async () => ({ state: "OPEN", store: device.store }) as const,
    clock: device.clock,
    random: device.random,
    fetch,
  };
  const app = onScreen(world, environment);
  await signIn(app);
  await app.see("This phone will work for");
  await app.press("Yes, this is our shop");
  await app.see("The phone belongs to the shop, not to you");
  await app.press("Use this phone");
  await app.see("What we record at this shop");
  await app.press("Next");
  await app.press("I have read this");
  await app.see("Who is on duty?");
  expect(app.text()).not.toContain("position");
  await app.press(/^Jane Wambui/);
  await app.see("Jane Wambui on duty");
  const paired = sent.find(({ path }) => path === "/devices");
  expect(JSON.parse(paired?.body ?? "{}")).toMatchObject({ locationId: SHOP.id });
});

test("one more person signs in on the shop's phone and serves under their own name", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  const { fetch } = counterServer();
  const app = onScreen(world, { ...world.environment, fetch });
  await app.press("Mary Akoth on duty");
  await app.press("Someone else");
  await signIn(app);
  await app.see("Jane Wambui, choose 4 digits that only you know");
  await app.type("6284");
  await app.press("Next");
  await app.type("6284");
  await app.press("Keep this number");
  await app.see("Jane Wambui on duty");
  await app.press("Jane Wambui on duty");
  await app.press(/^Mary Akoth/);
  await app.press("Go on without it");
  await app.see("Mary Akoth on duty");
});

test("someone who does not work at this shop is not let in, and nobody is on duty in their name", async () => {
  const world = await sampleWorld({ shop: [MARY] });
  const { fetch } = counterServer(false);
  const app = onScreen(world, { ...world.environment, fetch });
  await app.press("Mary Akoth on duty");
  await app.press("Someone else");
  await signIn(app);
  await app.see("You are not on this shop’s list");
  expect(app.text()).not.toContain("Jane Wambui");
  expect(app.text()).toContain("Mary Akoth on duty");
});

test("a person who leaves the shop goes off the phone, and what they recorded stays", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  const app = onScreen(world);
  await app.pressTab("More");
  await app.press(/^Settings/);
  await app.press("Take my name off this phone");
  await app.press("Take my name off");
  await app.see("Who is on duty?");
  expect(app.text()).not.toContain("Mary Akoth");
  expect(world.device.keys.values.has(`session.${MARY.id}`)).toBe(false);
  expect(app.text()).toContain("Rose Akinyi");
});

test("the badge is the shop's, whoever is on duty", async () => {
  const app = onScreen(await sampleWorld({ shop: [MARY, ROSE] }));
  await app.see("Here now");
  expect(app.text()).toContain("MNMama Njeri Shop");
});
