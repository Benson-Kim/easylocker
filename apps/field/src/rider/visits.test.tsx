// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { sampleWorld } from "../../preview/sample/world";
import { keptVisits, NOW, sampleServer } from "../../preview/sample/work";
import { answered, NOT_AVAILABLE } from "../work/answer";
import type { VisitsPort } from "../work/ports";
import { isFarFrom, VISIT_RULES } from "../work/visits";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const MINUTE = 60_000;

const serverWith = (visits: Partial<VisitsPort>) => {
  const server = sampleServer(() => NOW);
  return { ...server, visits: { ...server.visits, ...visits } as VisitsPort };
};

async function openVisits(world: Awaited<ReturnType<typeof sampleWorld>>) {
  const app = onScreen(world);
  await app.pressTab("More");
  await app.press("My visits and pay");
  return app;
}

test("a rider sees each visit, what it lacks and what is asked, and no amount", async () => {
  const app = await openVisits(await sampleWorld());
  await app.see("Counts for your pay");
  await app.press(/^A person still has to look at it/);
  await app.see("It is not a no");
  await app.see("The wait was shorter than asked");
  expect(app.text()).toContain("5 min");
  expect(app.text()).toContain("8 min");
  expect(app.text()).toContain("640 m from the pin");
  expect(app.text()).not.toMatch(/KES|paid already/);
});

test("the parcels of one stop lead to the one that counts, and only when it is here", async () => {
  const app = await openVisits(await sampleWorld());
  await app.press(/^Counted once for this stop/);
  await app.press("Open the visit that counts");
  await app.see("It is paid as you agreed");
  await app.back();
  await app.press(/^Counted with another visit/);
  await app.see("The two visits count as one");
  expect(app.text()).not.toContain("Open the visit that counts");
});

test("a decision is shown in the words of the person who made it", async () => {
  const app = await openVisits(await sampleWorld());
  await app.press(/Another reason/);
  await app.see("The guard at the gate confirmed that you were there.");
  expect(app.text()).toContain("Not on record");
});

test("without network the last list stays, with its time, and records not sent are said first", async () => {
  let isOnline = true;
  const list: VisitsPort["list"] = async () =>
    isOnline ? answered(keptVisits, NOW - 60 * MINUTE) : { state: "NO_NETWORK" };
  const world = await sampleWorld({ server: serverWith({ list }) });
  let app = await openVisits(world);
  await app.see("Counts for your pay");
  await app.settle();
  isOnline = false;
  world.phone.setOnline(false);
  app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4821 6640 55237/);
  await app.press("I am at the door");
  await app.press("Nobody here");
  await app.press("Not safe: leave now");
  await app.see("It is saved: “not safe”");
  app = await openVisits(world);
  await app.see("1 record is not sent");
  await app.see("Counts for your pay");
  expect(app.text()).toContain("As of 13:12");
});

test("an older server is said to be one, and the usual numbers stay", async () => {
  const older = { list: async () => NOT_AVAILABLE, terms: async () => NOT_AVAILABLE };
  const app = await openVisits(await sampleWorld({ server: serverWith(older) }));
  await app.see("This server cannot show your visits yet");
});

test("the server's own numbers are asked at the door, also after a restart without network", async () => {
  const terms = { ...VISIT_RULES, waitMs: 5 * MINUTE };
  let asked = 0;
  const port = {
    terms: async () => {
      asked += 1;
      return answered(terms, NOW);
    },
  };
  const world = await sampleWorld({ server: serverWith(port) });
  let app = onScreen(world);
  await app.pressTab("Holding");
  await vi.waitFor(() => expect(asked).toBe(1));
  await app.settle();
  world.phone.setOnline(false);
  const offline = serverWith({ terms: async () => ({ state: "NO_NETWORK" }) });
  app = onScreen(world, { ...world.restarted(), server: offline });
  await app.pressTab("Holding");
  await app.press(/4821 6640 55237/);
  await app.press("I am at the door");
  await app.press("Nobody here");
  await app.see("of 5 minutes");
});

test("the phone warns about the distance at which the server asks, and its own doubt counts", () => {
  const at = (distanceM: number | null, accuracy_m: number) => ({
    distanceM,
    position: { lat_e7: 0, lon_e7: 0, accuracy_m },
  });
  expect(isFarFrom(at(301, 0), VISIT_RULES)).toBe(true);
  expect(isFarFrom(at(400, 100), VISIT_RULES)).toBe(false);
  expect(isFarFrom(at(null, 5), VISIT_RULES)).toBe(false);
});
