// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import { COLLEAGUE, ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { settingsAdapter } from "./adapter";
import { found, grouped, plannedIn, typedValue, valueBefore, valueWords } from "./model";
import type { PastValue, Setting, SettingDetails, SettingsPort, WaitingChange } from "./port";
import { SettingPage } from "./SettingPage";
import { SettingsList } from "./SettingsList";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/settings",
}));

const DAY = 86_400_000;
const hours: Setting = {
  ...{ name: "pickup.staffed_window_hours", description: "Opening hours.", kind: "whole_number" },
  ...{ least: 1, most: 720, value: 48, source: "platform", isPerPlace: true },
  ...{ canDiffer: true, isUsed: true, needsTwo: false },
};
const limit: Setting = {
  ...{ ...hours, name: "grants.second_person_above_value", kind: "amount", value: "5000.00" },
  ...{ least: null, most: null, isPerPlace: false, canDiffer: false },
};
const past = (revision: number, change: Partial<PastValue> = {}): PastValue => ({
  ...{ id: `r${revision}`, revision, value: 48, from: Date.now() - 90 * DAY },
  ...{ by: COLLEAGUE, savedAt: Date.now() - 90 * DAY, reason: null, approvedBy: null },
  ...change,
});
const details: SettingDetails = {
  ...hours,
  ...{ asOf: Date.now(), version: 1, currency: "KES", placeName: null },
  history: { items: [past(1)], hasMore: false },
  ...{ keepsReason: false, waiting: null },
};
const port = {
  list: vi.fn<SettingsPort["list"]>(),
  load: vi.fn<SettingsPort["load"]>(),
  change: vi.fn<SettingsPort["change"]>(),
};
const words = createTranslator("en");

async function open(
  change: Partial<SettingDetails> = {},
  placeId: string | null = null,
  options: StaffTesting = {},
) {
  const shown = { ...details, ...change };
  port.load.mockResolvedValue(shown);
  const page = createElement(SettingPage, { port, name: shown.name, placeId });
  render(staffElement(page, { role: "operations", ...options }));
  await screen.findByText(/As of/);
}
const NEW = "New value, in opening hours";
const ask = async () => {
  await press(button("See what will happen"));
  return within(await screen.findByRole("dialog"));
};

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("changing a setting", () => {
  test("says the old and the new value, and sends what was typed for everywhere", async () => {
    await open();
    type(NEW, "72");
    const dialog = await ask();
    expect(dialog.getByText("From now on the service works with 72 opening hours.")).toBeTruthy();
    expect(dialog.getByText("A place or seller with a value of its own keeps it.")).toBeTruthy();
    port.change.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Save the new value" }));
    expect(port.change).toHaveBeenCalledExactlyOnceWith(
      {
        name: hours.name,
        placeId: null,
        version: 1,
        value: 72,
        from: null,
        reason: null,
        needsTwo: false,
      },
      expect.any(String),
    );
  });

  test.each(["0", "721", "", "4.5", "48"])("%j opens no question", async (typed) => {
    await open();
    type(NEW, typed);
    await press(button("See what will happen"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(
      screen.getByText(typed === "48" ? "This is the value already." : /1.*720/, {
        selector: "[id$=-problem] *, [id$=-problem]",
      }),
    ).toBeTruthy();
  });

  test("ten times the amount has to be typed again", async () => {
    await open({ ...limit, history: { items: [], hasMore: false } });
    type("New value, in KES", "50000");
    await press(button("See what will happen"));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.change(screen.getByLabelText(/^If KES.50,000 is right, type it again$/), {
      target: { value: "50,000" },
    });
    port.change.mockResolvedValue(null);
    await press((await ask()).getByRole("button", { name: "Save the new value" }));
    expect(port.change.mock.calls[0]?.[0].value).toBe("50000.00");
  });

  test("a later day starts at midnight in Nairobi, and today is not a later day", async () => {
    await open();
    type(NEW, "72");
    fireEvent.click(screen.getByLabelText("From a later day"));
    const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Nairobi" });
    fireEvent.change(screen.getByLabelText("First day"), {
      target: { value: today.format(Date.now()) },
    });
    await press(button("See what will happen"));
    expect(screen.getByText("Choose a day after today.")).toBeTruthy();
    fireEvent.change(screen.getByLabelText("First day"), { target: { value: "2099-02-01" } });
    port.change.mockResolvedValue(null);
    await press((await ask()).getByRole("button", { name: "Save the new value" }));
    expect(port.change.mock.calls[0]?.[0].from).toBe(Date.parse("2099-01-31T21:00:00Z"));
  });

  test("a colleague’s change is shown, what was typed stays, and nothing is sent again", async () => {
    await open();
    type(NEW, "72");
    port.change.mockRejectedValueOnce(refused(409, "stale_version"));
    port.load.mockResolvedValue({ ...details, version: 2, value: 60 });
    await press((await ask()).getByRole("button", { name: "Save the new value" }));
    expect(await screen.findByText("This changed while you were reading")).toBeTruthy();
    expect(screen.getAllByText("60 opening hours").length).toBeGreaterThan(0);
    expect(screen.getByLabelText<HTMLInputElement>(NEW).value).toBe("72");
    expect(port.change).toHaveBeenCalledTimes(1);
    port.change.mockResolvedValue(null);
    await press((await ask()).getByRole("button", { name: "Save the new value" }));
    expect(port.change.mock.calls[1]?.[0].version).toBe(2);
  });

  test("a value for one place says that the others keep theirs", async () => {
    await open({ version: 0, history: { items: [], hasMore: false } }, "p");
    type(NEW, "48");
    const dialog = await ask();
    expect(dialog.getByText("Every other place keeps its value.")).toBeTruthy();
  });
});

describe("a change that takes two people", () => {
  const two = {
    ...limit,
    needsTwo: true,
    keepsReason: true,
    history: { items: [], hasMore: false },
  };
  const waiting: WaitingChange = {
    ...{ id: "asked", value: "7500.00", from: null, reason: "The lawyer’s advice", by: ME },
    ...{ askedAt: Date.now(), endsAt: Date.now() + 3 * DAY },
  };
  const WHY = "Why? A colleague reads this before they agree";
  const fill = () => {
    type("New value, in KES", "7500");
    type(WHY, "The lawyer’s advice");
  };
  const send = async () => press((await ask()).getByRole("button", { name: "Ask a colleague" }));

  test("needs a reason, says that nothing changes yet, and asks", async () => {
    await open(two);
    type("New value, in KES", "7500");
    await press(button("See what will happen"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByText("Write the reason first.")).toBeTruthy();
    fill();
    const dialog = await ask();
    expect(dialog.getByText(/^KES.5,000 stays until a colleague agrees\.$/)).toBeTruthy();
    port.change.mockResolvedValue(null);
    port.load.mockResolvedValue({ ...details, ...two, waiting });
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.change.mock.calls[0]?.[0]).toMatchObject({
      ...{ value: "7500.00", reason: "The lawyer’s advice", needsTwo: true },
    });
    expect(await screen.findByText("You asked. Nothing has changed yet")).toBeTruthy();
    expect(await screen.findByText("A change waits for a second person")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
  });

  test("a waiting one leads to its request, and nothing else can be asked meanwhile", async () => {
    const from = Date.parse("2099-02-01T00:00:00Z");
    const items = [past(2, { value: "6000.00", from }), past(1, { value: "5000.00" })];
    await open({
      ...two,
      waiting: { ...waiting, by: COLLEAGUE },
      history: { items, hasMore: false },
    });
    expect(screen.getByRole("link", { name: "Look at it and answer" }).getAttribute("href")).toBe(
      "/approvals/setting/asked",
    );
    expect(screen.queryByRole("button", { name: "Take the plan back" })).toBeNull();
  });

  test("taking a plan back is a change too, so it is asked for with a reason", async () => {
    const from = Date.parse("2099-02-01T00:00:00Z");
    const items = [past(2, { value: "6000.00", from }), past(1, { value: "5000.00" })];
    await open({ ...two, version: 2, history: { items, hasMore: false } });
    await press(button("Take the plan back"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.change).not.toHaveBeenCalled();
    fireEvent.change(dialog.getByLabelText(WHY), { target: { value: "Too early" } });
    port.change.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.change.mock.calls[0]?.[0]).toMatchObject({
      ...{ value: "5000.00", from, reason: "Too early", needsTwo: true },
    });
  });

  test("someone who asked first is shown, and what was typed is not lost", async () => {
    await open(two);
    fill();
    port.change.mockRejectedValueOnce(refused(409, "setting_already_requested"));
    port.load.mockResolvedValue({ ...details, ...two, waiting: { ...waiting, by: COLLEAGUE } });
    await send();
    expect(await screen.findByText("Someone asked to change this already")).toBeTruthy();
    expect(await screen.findByText("Look at it and answer")).toBeTruthy();
    expect(port.change).toHaveBeenCalledTimes(1);
  });

  test("a lost answer is looked up by the request it would have made", async () => {
    await open(two);
    fill();
    port.change.mockRejectedValueOnce(lost());
    port.load.mockResolvedValue({ ...details, ...two, waiting });
    await send();
    await press(button("See what happened"));
    expect(await screen.findByText("The record changed after you asked")).toBeTruthy();
    expect(screen.getByText("Look at your request")).toBeTruthy();
  });

  test("a request that could not be looked for is said, not taken as none", async () => {
    await open({ ...two, waiting: "unread" });
    expect(screen.getByText(/^We could not see whether a change is waiting/)).toBeTruthy();
    expect(button("See what will happen")).toBeTruthy();
  });
});

test("where one person is enough, a reason may be given and is kept", async () => {
  await open({ keepsReason: true });
  type(NEW, "72");
  type("Why? You may leave this empty", "ab");
  await press(button("See what will happen"));
  expect(screen.queryByRole("dialog")).toBeNull();
  type("Why? You may leave this empty", "Shops asked for it");
  port.change.mockResolvedValue(null);
  await press((await ask()).getByRole("button", { name: "Save the new value" }));
  expect(port.change.mock.calls[0]?.[0]).toMatchObject({
    ...{ reason: "Shops asked for it", needsTwo: false },
  });
});

describe("a planned change", () => {
  const from = Date.parse("2099-02-01T00:00:00Z");
  const items = [past(2, { value: 72, from }), past(1)];

  test("still takes over after a change that counts at once, and the page says so", async () => {
    await open({ version: 2, history: { items, hasMore: false } });
    type(NEW, "60");
    const dialog = await ask();
    expect(
      dialog.getByText(/still takes over: 72 opening hours from 1 February 2099/),
    ).toBeTruthy();
  });

  test("is taken back by keeping the value before it, from the same moment", async () => {
    await open({ version: 2, history: { items, hasMore: false } });
    await press(button("Take the plan back"));
    port.change.mockResolvedValue(null);
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Take the plan back" }));
    expect(port.change.mock.calls[0]?.[0]).toEqual({
      ...{ name: hours.name, placeId: null, version: 2, value: 48, from },
      ...{ reason: null, needsTwo: false },
    });
  });

  test("of two for one moment only the later one counts", () => {
    const back = past(3, { from });
    expect(plannedIn([back, ...items], Date.now())).toEqual([back]);
    expect(valueBefore(items, from)?.revision).toBe(1);
    expect(valueBefore(items, 0)).toBeNull();
  });
});

describe("what cannot be changed", () => {
  test.each([
    ["not used yet", { isUsed: false }, null, {}, /changing it would do nothing/],
    ["not for one place", { isPerPlace: false }, "p", {}, /^One place cannot have/],
    ["only to be read", {}, null, { without: ["settings.manage"] }, /^You can read this/],
  ])("%s", async (_name, change, placeId, options, why) => {
    await open(change, placeId, options);
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
    expect(screen.getByText(why)).toBeTruthy();
  });

  test("earlier values that could not be read are not called none", async () => {
    await open({ history: null });
    expect(screen.getByText(/^We could not read the earlier values/)).toBeTruthy();
    expect(screen.queryByText("Nobody has changed it here.")).toBeNull();
  });
});

describe("the list", () => {
  const strange = { ...hours, name: "storage.x_days", description: "Something new.", value: 1 };

  test("finds by the plain name and by the server’s", async () => {
    port.list.mockResolvedValue({
      ...{ asOf: Date.now(), settings: [hours, limit, strange], currency: "KES", placeName: null },
    });
    render(staffElement(createElement(SettingsList, { port, placeId: null })));
    expect(await screen.findByText("How long a parcel may wait at a shop")).toBeTruthy();
    type("Find a setting", "second_person");
    expect(screen.queryByText("How long a parcel may wait at a shop")).toBeNull();
    expect(screen.getByText("KES 5,000")).toBeTruthy();
    type("Find a setting", "nothing like this");
    expect(screen.getAllByText("No setting has these words.").length).toBeGreaterThan(0);
  });

  test("a setting this page has never heard of is still there, in the server’s words", () => {
    expect(grouped([strange, hours]).map((one) => one.group)).toEqual(["collect", "rest"]);
    expect(found([strange], "something", words)).toEqual([strange]);
    expect(valueWords(1, { ...strange, currency: null }, words)).toBe("1 day");
  });
});

test.each([
  ["whole_number", "1,000", null],
  ["whole_number", "700", 700],
  ["amount", "1500.5", "1500.50"],
  ["amount", "-1", null],
  ["currency", "KES", "KES"],
  ["currency", "kes", null],
  ["switch", "off", false],
  ["something_new", "1", null],
])("a %s typed as %j", (kind, text, wanted) => {
  expect(typedValue({ ...hours, kind }, text)).toBe(wanted);
});

test("the values of a place are asked for by its id, and its name only when it may be seen", async () => {
  const asks: string[] = [];
  const item = {
    ...{ name: "a.b", description: "", kind: "amount", minimum: null, maximum: null },
    ...{ value: "1.00", source: "default", allowed_scopes: ["platform"], in_use: true },
    ...{ version: 0, as_of: "2026-12-24T08:00:00Z" },
  };
  const api = {
    read: (path: string, _signal: AbortSignal, query?: object) => {
      asks.push(`${path} ${JSON.stringify(query ?? {})}`);
      return path.endsWith("/history")
        ? Promise.reject(refused(503, "unavailable"))
        : Promise.resolve(item);
    },
  } as unknown as ApiClient;
  const adapter = settingsAdapter(api, { seesPlaces: false });
  const shown = await adapter.load("a.b", "p", new AbortController().signal);
  expect(shown.history).toBeNull();
  expect(asks).toEqual([
    '/settings/a.b {"location_id":"p"}',
    "/settings/pricing.currency {}",
    '/settings/a.b/history {"location_id":"p","limit":50}',
  ]);
});

describe("what is asked of the server", () => {
  const item = {
    ...{ name: "grants.max_tries", description: "", kind: "whole_number", minimum: 3, maximum: 10 },
    ...{ value: 5, source: "default", allowed_scopes: ["platform"], in_use: true, version: 0 },
    ...{ as_of: "2026-12-24T08:00:00Z" },
  };
  const requestFor = (name: string, change: object = {}) => ({
    ...{ id: name, version: 1, name, organisation_id: null, location_id: null, value: 6 },
    ...{ setting_version: 0, effective_from: null, reason: "Why", status: "open" },
    ...{ requested_by: COLLEAGUE, created_at: item.as_of, expires_at: item.as_of },
    ...{ decided_by: null, decided_at: null },
    ...change,
  });
  function serverWith(setting: object, requests: readonly object[] = []) {
    const asks: string[] = [];
    const sent: unknown[] = [];
    const api = {
      read: (path: string) => {
        asks.push(path);
        if (path.endsWith("/history")) return Promise.resolve({ items: [], next_cursor: null });
        if (path === "/setting-requests") {
          return Promise.resolve({ as_of: item.as_of, items: requests, next_cursor: null });
        }
        return Promise.resolve(setting);
      },
      write: (method: string, path: string, _key: string, body: unknown) => {
        sent.push([method, path, body]);
        return Promise.resolve(null);
      },
    } as unknown as ApiClient;
    return { asks, sent, adapter: settingsAdapter(api, { seesPlaces: false }) };
  }
  const { signal } = new AbortController();
  const change = {
    ...{ name: item.name, placeId: null, version: 0, value: 6, from: null, reason: null },
    needsTwo: false,
  };

  test("a server that does not say how many people it takes is asked as before", async () => {
    const { adapter, asks, sent } = serverWith(item);
    const shown = await adapter.load(item.name, null, signal);
    expect(shown).toMatchObject({ needsTwo: false, keepsReason: false, waiting: null });
    expect(asks).not.toContain("/setting-requests");
    await adapter.change(change, "k");
    expect(sent).toEqual([
      ["PUT", "/settings/grants.max_tries", { version: 0, value: 6, effective_from: null }],
    ]);
  });

  test("the waiting request is the one for this setting, everywhere, that nobody answered", async () => {
    const others = [
      requestFor("grants.max_codes"),
      requestFor(item.name, { id: "old", status: "lapsed" }),
      requestFor(item.name, { id: "elsewhere", location_id: "p" }),
    ];
    const two = { ...item, needs_two_people: true };
    const none = await serverWith(two, others).adapter.load(item.name, null, signal);
    expect(none).toMatchObject({ needsTwo: true, keepsReason: true, waiting: null });
    const one = serverWith(two, [...others, requestFor(item.name)]);
    const shown = await one.adapter.load(item.name, null, signal);
    expect(shown.waiting).toMatchObject({ id: item.name, value: 6, by: COLLEAGUE });
    await one.adapter.change({ ...change, reason: "Why", needsTwo: true }, "k");
    expect(one.sent).toEqual([
      [
        ...["POST", "/setting-requests"],
        { name: item.name, version: 0, value: 6, effective_from: null, reason: "Why" },
      ],
    ]);
  });
});
