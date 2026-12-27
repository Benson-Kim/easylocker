import type { ComponentType } from "react";

import type { Position } from "../offline/wire/payloads";
import type { Place } from "../work/ports";

/** `ASK`: the system will still show its question. `BLOCKED`: only the settings can change it. */
export type Permission = "ALLOWED" | "ASK" | "BLOCKED";

export interface ScannerProps {
  readonly isLit: boolean;
  readonly onCode: (text: string) => void;
  readonly onBroken: () => void;
}

export interface Battery {
  readonly percent: number;
  readonly isCharging: boolean;
}

/** One short sound and shake for right, two low ones for wrong, and another for a repeat. */
export type Feeling = "RIGHT" | "WRONG" | "AGAIN";

type Stop = () => void;

/** What the screens use of the phone. Nothing here may stop a hand-over by failing. */
export interface Phone {
  readonly Scanner: ComponentType<ScannerProps>;
  readonly camera: {
    readonly permission: () => Promise<Permission>;
    readonly ask: () => Promise<Permission>;
  };
  readonly position: {
    readonly permission: () => Promise<Permission>;
    readonly ask: () => Promise<Permission>;
    /** Starts from the rider's own press. Says whether it is on. */
    readonly startShift: (words: {
      readonly title: string;
      readonly line: string;
    }) => Promise<boolean>;
    readonly endShift: () => Promise<void>;
    /** Null when the phone cannot say within a few seconds. */
    readonly read: () => Promise<Position | null>;
  };
  readonly feel: (
    feeling: Feeling,
    use: { readonly sound: boolean; readonly vibration: boolean },
  ) => void;
  readonly open: {
    readonly appSettings: () => Promise<void>;
    readonly clockSettings: () => Promise<void>;
    readonly map: (place: Place) => Promise<void>;
    /** Opens the dialler with the number in it. The person presses the button. */
    readonly dialler: (number: string) => Promise<void>;
  };
  readonly guardScreen: (isGuarded: boolean) => Promise<void>;
  readonly battery: () => Promise<Battery | null>;
  readonly isOnline: () => boolean;
  readonly onNetwork: (changed: (isOnline: boolean) => void) => Stop;
  readonly onFront: (cameToFront: () => void) => Stop;
  /** Never goes back and does not follow the clock. */
  readonly elapsedMs: () => number;
}
