// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import { ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { devicesAdapter } from "./adapter";
import { DevicePage } from "./DevicePage";
import { deviceFilterFrom, devicesHref, possibleActs } from "./model";
import type { Device, DeviceDetails, DevicesPort } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/devices/d",
}));

const HOUR = 3_600_000;
const device: Device = {
  ...({ id: "d", version: 3, kind: "field_phone", status: "active", userId: "u" } as const),
  ...{ placeId: null, appVersion: "3.2.0", model: null, keyKept: "TEE", batteryPercent: 64 },
  ...{ lastHeardAt: Date.now(), lastNumber: 210, completeThrough: 210, replacesId: null },
  ...{ flag: null, pairedAt: Date.now() - 900 * HOUR, blocked: null, held: null },
};
const details: DeviceDetails = {
  ...device,
  ...{ asOf: Date.now(), placeName: null, old: null, problems: { items: [], hasMore: false } },
};
const names = ["list", "load", "approve", "hold", "release", "block"] as const;
const port = Object.fromEntries(names.map((name) => [name, vi.fn()])) as {
  [Name in (typeof names)[number]]: ReturnType<typeof vi.fn<DevicesPort[Name]>>;
};

async function open(change: Partial<DeviceDetails> = {}, options: StaffTesting = {}) {
  port.load.mockResolvedValue({ ...details, ...change });
  render(staffElement(createElement(DevicePage, { port, deviceId: "d" }), options));
  await screen.findByText(/As of/);
}
const asked = async (name: string) => {
  await press(button(name));
  const dialog = within(await screen.findByRole("dialog"));
  return { ...dialog, confirm: () => press(dialog.getByRole("button", { name })) };
};

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("a device that waits", () => {
  const waiting = { status: "registered", lastNumber: 0, completeThrough: 0 } as const;

  test("is approved only by someone who says they checked, each time anew", async () => {
    await open(waiting);
    const first = await asked("Approve");
    await first.confirm();
    expect(first.getByText("Do this first, then say yes.")).toBeTruthy();
    expect(port.approve).not.toHaveBeenCalled();
    fireEvent.click(first.getByRole("checkbox"));
    await press(first.getByRole("button", { name: "Not yet" }));
    const second = await asked("Approve");
    expect(second.getByRole<HTMLInputElement>("checkbox").checked).toBe(false);
    fireEvent.click(second.getByRole("checkbox"));
    await second.confirm();
    expect(port.approve).toHaveBeenCalledExactlyOnceWith(
      { deviceId: "d", version: 3 },
      expect.any(String),
    );
  });

  test("is never approved by the person who uses it, who can still take it back", async () => {
    await open({ ...waiting, userId: ME });
    expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
    expect(screen.getByText(/^This device is yours/)).toBeTruthy();
    expect(button("Turn it down")).toBeTruthy();
  });

  test("says that the old one is blocked with it, and shows what the old one still lacks", async () => {
    await open({ ...waiting, replacesId: "o", old: { ...device, id: "o", completeThrough: 204 } });
    expect(screen.getByText("Some between 205 and 210")).toBeTruthy();
    const { getByText } = await asked("Approve");
    expect(getByText(/^The old device is blocked for good in the same moment/)).toBeTruthy();
  });

  test("closes the question when the server knows that this person paired it", async () => {
    await open(waiting);
    port.approve.mockRejectedValue(refused(403, "own_device"));
    const { getByRole, confirm } = await asked("Approve");
    fireEvent.click(getByRole("checkbox"));
    await confirm();
    expect(await screen.findByText("A colleague has to decide this")).toBeTruthy();
  });
});

describe("putting on hold", () => {
  test("asks why and what happened, says who is told, and that a lost one loses its codes", async () => {
    await open();
    const { getByText, getByLabelText, confirm } = await asked("Put on hold");
    await confirm();
    expect(getByText("Choose what happened.")).toBeTruthy();
    expect(port.hold).not.toHaveBeenCalled();
    fireEvent.click(getByLabelText("Somebody complained about its user"));
    expect(getByText(/^It gets no new codes\. Those on it work/)).toBeTruthy();
    fireEvent.click(getByLabelText("It was stolen"));
    expect(getByText("It gets no new codes, and those on it stop too.")).toBeTruthy();
    expect(getByText(/^Whoever uses it\. They can earn nothing/)).toBeTruthy();
    type("What happened?", "Taken from the rider in Thika");
    await confirm();
    expect(port.hold.mock.calls[0]?.[0]).toEqual({
      ...{ deviceId: "d", version: 3, reason: "STOLEN", note: "Taken from the rider in Thika" },
    });
  });

  test("whoever held it for a theft does not let it work again", async () => {
    const held = { at: Date.now(), reason: "THEFT", note: "Two parcels gone", by: ME } as const;
    await open({ status: "suspended", held });
    expect(screen.getByText("Two parcels gone")).toBeTruthy();
    expect(screen.getByText(/so somebody else lets it work again/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Let it work again" })).toBeNull();
    cleanup();
    await open({ status: "suspended", held: { ...held, reason: "LOST" } });
    expect(screen.getByRole("button", { name: "Let it work again" })).toBeTruthy();
  });
});

describe("blocking", () => {
  test("needs a reason, says that codes go on working, and offers no way back", async () => {
    await open();
    const { getByText, getByLabelText, confirm } = await asked("Block it for good");
    expect(getByText(/^The codes on it stop\. New ones go out by themselves/)).toBeTruthy();
    expect(getByText(/^Without a network it can still take an old code/)).toBeTruthy();
    expect(getByText(/You cannot take this back/)).toBeTruthy();
    await confirm();
    expect(getByText("Choose what happened.")).toBeTruthy();
    expect(port.block).not.toHaveBeenCalled();
    fireEvent.click(getByLabelText("Lost or stolen"));
    await confirm();
    expect(port.block.mock.calls[0]?.[0]).toEqual({
      ...{ deviceId: "d", version: 3, reason: "REPORTED_LOST", trusted: null },
    });
  });

  test("asks about missing records only when there are any, and trusts none by itself", async () => {
    await open({ completeThrough: 204 });
    const { getByText, getByLabelText, confirm } = await asked("Block it for good");
    fireEvent.click(getByLabelText("Lost or stolen"));
    await confirm();
    expect(getByText("Choose what happens to them.")).toBeTruthy();
    expect(port.block).not.toHaveBeenCalled();
    fireEvent.click(getByLabelText(/^A person looks at each one first/));
    expect(getByText(/^Anything it sends after record 204 does not count/)).toBeTruthy();
    await confirm();
    expect(port.block.mock.calls[0]?.[0]).toMatchObject({ trusted: 204 });
  });

  test("the news of an earlier step goes when the next one is asked", async () => {
    await open();
    port.hold.mockRejectedValue(lost());
    const first = await asked("Put on hold");
    fireEvent.click(first.getByLabelText("It is lost"));
    type("What happened?", "Left in a matatu");
    await first.confirm();
    port.load.mockResolvedValue({ ...details, version: 4, status: "suspended" });
    await press(screen.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText("The record changed after you asked")).toBeTruthy();
    await press(screen.getByRole("button", { name: "Let it work again" }));
    await screen.findByRole("dialog");
    expect(screen.queryByText("The record changed after you asked")).toBeNull();
  });

  test("the question stays open while its answer is on the way", async () => {
    await open();
    let answer: (value: unknown) => void = () => undefined;
    port.hold.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    const first = await asked("Put on hold");
    fireEvent.click(first.getByLabelText("It is lost"));
    type("What happened?", "Left in a matatu");
    await first.confirm();
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape", code: "Escape", keyCode: 27 });
    expect(screen.getByRole("dialog").textContent).toContain("What will happen");
    port.load.mockResolvedValue({ ...details, version: 4, status: "suspended" });
    await act(async () => {
      answer(null);
      await Promise.resolve();
    });
    expect(await screen.findByText("It is on hold")).toBeTruthy();
  });

  test("a lost answer is never sent again by itself", async () => {
    await open();
    port.block.mockRejectedValue(refused(0, "offline"));
    const { getByLabelText, confirm } = await asked("Block it for good");
    fireEvent.click(getByLabelText("Lost or stolen"));
    await confirm();
    expect(port.block).toHaveBeenCalledTimes(1);
    port.load.mockResolvedValue({
      ...{ ...details, version: 4, status: "revoked" },
      blocked: { at: Date.now(), reason: "REPORTED_LOST", trusted: 210 },
    });
    await press(screen.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText("Last record we trust")).toBeTruthy();
    expect(port.block).toHaveBeenCalledTimes(1);
  });
});

describe("what the page shows", () => {
  test("someone who may only read gets no buttons, and is told who can", async () => {
    await open({}, { without: ["devices.manage"] });
    expect(screen.queryByRole("button", { name: "Block it for good" })).toBeNull();
    expect(screen.getByText(/^You can read this/)).toBeTruthy();
  });

  test("silence is not called a fault", async () => {
    await open({ lastHeardAt: Date.now() - 44 * HOUR });
    expect(screen.getByText("Nothing heard for 44 hours. We do not know why")).toBeTruthy();
  });

  test("a mark the page does not know is still a mark", async () => {
    await open({ flag: "SOMETHING_NEW" });
    expect(screen.getByText("Something about its records is not right")).toBeTruthy();
    expect(screen.queryByText(/SOMETHING_NEW/)).toBeNull();
  });

  test("offline, nothing can be pressed and the number to read out is there", async () => {
    await open();
    cleanup();
    render(
      staffElement(createElement(DevicePage, { port, deviceId: "d" }), { online: true }),
    ).rerender(staffElement(createElement(DevicePage, { port, deviceId: "d" }), { online: false }));
    expect(await screen.findByText(/^You are offline\. To block a device now/)).toBeTruthy();
    expect(button("Block it for good")).toHaveProperty("disabled", true);
  });
});

test("nobody lets their own device work, and everybody may stop it", () => {
  expect(possibleActs({ status: "suspended" }, true)).toEqual(["block"]);
  expect(possibleActs({ status: "suspended" }, false)).toEqual(["release", "block"]);
  expect(possibleActs({ status: "active" }, true)).toEqual(["hold", "block"]);
  expect(possibleActs({ status: "revoked" }, false)).toEqual([]);
});

test("the address says what is shown, and anything else in it is left out", () => {
  expect(deviceFilterFrom({ show: "silent", kind: "desk" })).toEqual({
    ...{ show: "silent", kind: "desk" },
  });
  expect(deviceFilterFrom({ show: "<b>", kind: ["desk"] })).toEqual({ show: null, kind: null });
  expect(devicesHref({ show: "silent", kind: null })).toBe("/devices?show=silent");
});

test("the server is asked for what was chosen, and only for what the person may see", async () => {
  const asks: string[] = [];
  const found = {
    ...{ id: "d", version: 1, kind: "desk", status: "registered", user_id: null },
    ...{ location_id: "l", replaces_device_id: "o", as_of: "2026-12-24T08:00:00Z" },
    ...{ created_at: "2026-12-24T08:00:00Z", revoked_at: null, flagged_at: null },
    ...{ last_contact_at: null, items: [], next_cursor: null },
  };
  const api = {
    read: (path: string, _signal: AbortSignal, query?: object) => {
      asks.push(`${path} ${JSON.stringify(query ?? {})}`);
      return path === "/devices/o"
        ? Promise.reject(refused(503, "unavailable"))
        : Promise.resolve(found);
    },
  } as unknown as ApiClient;
  const { signal } = new AbortController();
  const adapter = devicesAdapter(api, { seesPlaces: false, seesProblems: false });
  await adapter.list({ show: "silent", kind: "desk" }, null, signal);
  expect(asks.pop()).toContain('"kind":"desk","silent_hours":24');
  const shown = await adapter.load("d", signal);
  expect(asks.map((one) => one.split(" ")[0])).toEqual(["/devices/d", "/devices/o"]);
  expect(shown.old).toBe("unread");
  expect(shown.problems).toBeNull();
});
