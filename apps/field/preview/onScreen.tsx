import { configure, fireEvent, screen } from "@testing-library/dom";
import decodeQR from "qr/decode.js";
import { act } from "react";
import { createRoot, type Root as Drawn } from "react-dom/client";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { type Environment, Root } from "../src/app/Root";
import { BackHandler } from "./reactNative.mjs";
import type { World } from "./sample/world";

const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
const AREA = { insets: NONE, frame: { x: 0, y: 0, width: 360, height: 740 } };

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
configure({
  getElementError: (message) =>
    new Error(`${message?.split("\n")[0]} | ${document.body.textContent?.slice(0, 700)}`),
  asyncWrapper: async (wait) => wait(),
  eventWrapper: (fire) => {
    let result: unknown;
    act(() => {
      result = fire();
    });
    return result as never;
  },
});

let drawn: Drawn | null = null;

/** What closing the app does to the screen. The disk stays. */
export function cleanup(): void {
  const old = drawn;
  drawn = null;
  if (old) act(() => old.unmount());
  document.body.replaceChildren();
}

async function until<Found>(look: () => Found): Promise<Found> {
  for (let turn = 0; ; turn += 1) {
    try {
      return look();
    } catch (error) {
      if (turn > 200) throw error;
      await soon();
    }
  }
}

/** Asking the library for a role costs a quarter of a test's time. The app writes every role itself. */
function named(role: string, name: string | RegExp): HTMLElement {
  for (const item of document.querySelectorAll<HTMLElement>(`[role=${role}]`)) {
    const words = item.getAttribute("aria-label") ?? item.textContent ?? "";
    if (typeof name === "string" ? words === name : name.test(words)) return item;
  }
  const shown = document.body.textContent?.slice(0, 700);
  throw new Error(`no ${role} named ${String(name)} | ${shown}`);
}

const soon = () => act(() => new Promise<void>((resolve) => setTimeout(resolve, 5)));

const DOTS = 4;

/** Reads the square on the screen from its drawing, as the camera of another phone would. */
export function squareOn(label: string): string {
  const drawing = document.querySelector(`[aria-label="${label}"] svg`);
  const cells = Number(drawing?.getAttribute("viewBox")?.split(" ")[2] ?? 0);
  const size = cells * DOTS;
  const data = new Uint8Array(size * size * 4).fill(255);
  const path = drawing?.querySelector("path")?.getAttribute("d") ?? "";
  for (const [, x, y] of path.matchAll(/M(\d+) (\d+)/g)) {
    for (let row = Number(y) * DOTS; row < (Number(y) + 1) * DOTS; row += 1) {
      for (let column = Number(x) * DOTS; column < (Number(x) + 1) * DOTS; column += 1) {
        data.fill(0, (row * size + column) * 4, (row * size + column) * 4 + 3);
      }
    }
  }
  return decodeQR({ width: size, height: size, data });
}

/** The whole app on a phone made of switches, as a person would use it. */
export function onScreen(world: World, environment: Environment = world.environment) {
  cleanup();
  const place = document.body.appendChild(document.createElement("div"));
  const root = createRoot(place);
  drawn = root;
  act(() =>
    root.render(
      <SafeAreaProvider initialMetrics={AREA}>
        <Root environment={environment} />
      </SafeAreaProvider>,
    ),
  );
  const text = () => document.body.textContent ?? "";
  const see = (words: string | RegExp) =>
    until(() => {
      const isThere = typeof words === "string" ? text().includes(words) : words.test(text());
      if (!isThere) throw new Error(`not on the screen: ${String(words)}\n${text().slice(0, 600)}`);
    });
  const button = (name: string | RegExp) => until(() => named("button", name));
  const effort = { presses: 0, digits: 0, scans: 0 };
  const press = async (name: string | RegExp) => {
    const target = await button(name);
    const isDigit = typeof name === "string" && /^\d$/.test(name);
    effort[isDigit ? "digits" : "presses"] += 1;
    await click(target);
  };
  const click = (target: HTMLElement) => act(async () => void fireEvent.click(target));
  const type = async (digits: string) => {
    for (const digit of digits) await press(digit);
  };
  return {
    /** What the person had to do so far. */
    effort,
    see,
    text,
    press,
    click,
    button,
    type,
    pressTab: async (name: string | RegExp) => {
      effort.presses += 1;
      const tab = await until(() => named("tab", name));
      await act(async () => fireEvent.click(tab));
    },
    choose: async (name: string | RegExp) => {
      effort.presses += 1;
      const option = await until(() => named("radio", name));
      await act(async () => fireEvent.click(option));
    },
    check: async (name: string | RegExp) => {
      effort.presses += 1;
      const box = await until(() => named("checkbox", name));
      await act(async () => fireEvent.click(box));
    },
    write: async (label: string, value: string) => {
      effort.digits += value.replace(/\D/g, "").length;
      const field = await until(() => screen.getByLabelText(label));
      await act(async () => fireEvent.change(field, { target: { value } }));
    },
    show: (label: string) => {
      effort.scans += 1;
      return act(async () => world.phone.show(label));
    },
    /** The phone's own back button. False means that the app would close. */
    back: async () => {
      let isTaken = false;
      await act(async () => {
        isTaken = BackHandler.press();
      });
      return isTaken;
    },
    settle: () => act(async () => void (await world.device.disk.idle())),
  };
}
