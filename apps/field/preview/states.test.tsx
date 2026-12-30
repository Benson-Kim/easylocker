// @vitest-environment happy-dom
import { act, useMemo } from "react";
import { createRoot } from "react-dom/client";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { type Language, LanguageContext, RoleContext, useText } from "../src/i18n/translate";
import { Shell } from "../src/ui/shell";
import { syncWords } from "../src/ui/syncWords";
import { NOW } from "./sample/work";
import { shopShell } from "./shopStates";
import { type State, states, WELL } from "./states";

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });

const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
const AREA = { insets: NONE, frame: { x: 0, y: 0, width: 360, height: 740 } };
const no = () => undefined;
const complaints: string[] = [];
beforeEach(() => {
  complaints.length = 0;
  for (const how of ["error", "warn"] as const) {
    vi.spyOn(console, how).mockImplementation((...words) => void complaints.push(words.join(" ")));
  }
});
afterEach(() => {
  vi.restoreAllMocks();
  document.body.replaceChildren();
});

function Shown({ state }: { readonly state: State }) {
  const words = useText();
  const shell = useMemo(
    () => ({
      now: () => NOW,
      initials: "KO",
      sync: syncWords(state.status ?? WELL, !state.isOffline, NOW, words),
      newNotices: 0,
      openTab: no,
      leaveTab: () => false,
      openRecords: no,
      openNotices: no,
      openHelp: no,
      callSupport: no,
      hasSupport: true,
      otherLanguage: null,
      ...(state.isShop ? shopShell(words.t) : {}),
    }),
    [state, words],
  );
  return <Shell.Provider value={shell}>{state.show()}</Shell.Provider>;
}

function draw(state: State, language: Language): HTMLElement {
  const place = document.body.appendChild(document.createElement("div"));
  act(() =>
    createRoot(place).render(
      <LanguageContext.Provider value={language}>
        <SafeAreaProvider initialMetrics={AREA}>
          <RoleContext.Provider value={state.isShop ? "SHOP" : "RIDER"}>
            <Shown state={state} />
          </RoleContext.Provider>
        </SafeAreaProvider>
      </LanguageContext.Provider>,
    ),
  );
  return place;
}

const PRESSED = "[role=button],[role=radio],[role=checkbox],[role=tab]";
const RESULT_ONLY = /^(s1|s2|r0|pb3-square-large)/;

test.each(Object.keys(states))("%s says what it is, in both languages", (id) => {
  const state = states[id];
  if (state === undefined) throw new Error("no such state");
  const [en, sw] = [draw(state, "en"), draw(state, "sw")];
  for (const page of [en, sw]) {
    expect(page.textContent).not.toMatch(/undefined|null|NaN|\{\w+\}|\[object/);
    for (const item of page.querySelectorAll(PRESSED)) {
      expect(item.getAttribute("aria-label") ?? item.textContent).toMatch(/\S/);
    }
  }
  expect(sw.textContent).not.toBe(en.textContent);
  if (!RESULT_ONLY.test(id) && !id.startsWith("help")) {
    expect([...en.querySelectorAll("[role=button]")].map((item) => item.textContent)).toContain(
      "Help",
    );
  }
  expect(complaints).toEqual([]);
});
