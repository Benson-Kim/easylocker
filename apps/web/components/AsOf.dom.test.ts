// @vitest-environment happy-dom
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import { createElement, useCallback } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { createApiClient } from "../lib/api/client";
import { type Clock, useClock } from "../lib/clock/ClockProvider";
import { createServerClock } from "../lib/clock/serverClock";
import { NOW, pageElement } from "../lib/testing/page";
import { useOnlineLoad } from "../lib/useOnlineLoad";
import { AsOf } from "./AsOf";

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

let passed = 0;
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  passed = 0;
});

const answering = vi.fn<typeof fetch>(async () => {
  const at = new Date(NOW + passed);
  return new Response(JSON.stringify({ as_of: at.toISOString() }), {
    headers: { Date: at.toUTCString() },
  });
});

function Page() {
  const clock = useClock();
  const load = useCallback(
    async (signal: AbortSignal) =>
      Date.parse((await createApiClient({ clock, fetch: answering }).session(signal)).as_of),
    [clock],
  );
  const { state, staleAfter } = useOnlineLoad(load, true);
  return state.kind === "ready"
    ? createElement(AsOf, { at: state.value, staleAfter, onRefresh: vi.fn(), subject: "page" })
    : null;
}

const show = (clock: Clock) => render(pageElement(createElement(Page), "en", clock));

test.each([
  ["a day ahead", DAY],
  ["an hour behind", -60 * MINUTE],
])("on a phone that is %s, only what is old is called old", async (_, wrong) => {
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  show(createServerClock({ shown: () => NOW + wrong + passed, steady: () => passed }));
  await waitFor(() => expect(screen.getByText("As of 14:12")).toBeDefined());
  expect(screen.queryByText(/old\./)).toBeNull();
  await waitFor(() => expect(vi.getTimerCount()).toBeGreaterThan(0));
  passed = 20 * MINUTE;
  act(() => {
    vi.advanceTimersByTime(MINUTE);
  });
  expect(screen.getByText(/This is 20 minutes old/)).toBeDefined();
});
