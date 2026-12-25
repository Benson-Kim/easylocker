import { bookingScreen } from "./booking";
import { parcelDetailScreen } from "./parcelDetail";
import { parcelListScreen } from "./parcelList";
import { signInScreen } from "./signIn";
import type { DemoScreen, DemoState } from "./types";

export const demoScreens = {
  A1: signInScreen,
  A2: parcelListScreen,
  A3: parcelDetailScreen,
  A4: bookingScreen,
} as const satisfies Record<string, DemoScreen>;

export type DemoScreenId = keyof typeof demoScreens;
export const DEMO_SCREEN_IDS = Object.keys(demoScreens) as DemoScreenId[];

export function screenStates(id: DemoScreenId): [string, DemoState][] {
  return Object.entries(demoScreens[id].states);
}

/** The state asked for, or the first one of the screen. */
export function screenState(id: DemoScreenId, wanted: unknown): string {
  const names = screenStates(id).map(([name]) => name);
  return names.find((name) => name === wanted) ?? names[0] ?? "";
}

const addresses: readonly (readonly [RegExp, DemoScreenId])[] = [
  [/^\/parcels$/, "A2"],
  [/^\/parcels\/[^/]+$/, "A3"],
  [/^\/book$/, "A4"],
];

/** The screen that answers an address of the app. Null when the demo has none for it. */
export function screenAt(path: string): DemoScreenId | null {
  const [address = ""] = path.split("?");
  return addresses.find(([pattern]) => pattern.test(address))?.[1] ?? null;
}
