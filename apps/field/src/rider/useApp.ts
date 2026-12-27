import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";

import type { Clock } from "../offline/ports";
import type { FieldStatus } from "../offline/statusFeed";
import type { Position } from "../offline/wire/payloads";
import type { Route } from "../navigation/stack";
import type { Feeling, Phone } from "../phone/ports";
import type { Preferences } from "../screens/me";
import { numberToCall } from "./actions";
import type { DeskView, RiderDesk } from "./riderDesk";

export interface Go {
  readonly open: (route: Route) => void;
  readonly swap: (route: Route) => void;
  readonly back: () => void;
  readonly home: () => void;
}

export interface AppValue {
  readonly desk: RiderDesk;
  readonly phone: Phone;
  readonly clock: Clock;
  readonly go: Go;
  readonly preferences: Preferences;
  readonly changePreferences: (preferences: Preferences) => void;
  readonly supportNumber: string | null;
  readonly version: string;
  readonly signOut: () => Promise<void>;
  readonly noticeReadAtMs: number | null;
}

export const AppContext = createContext<AppValue | null>(null);

export function useApp(): AppValue {
  const value = useContext(AppContext);
  if (value === null) throw new Error("this screen needs a signed-in, paired phone");
  return value;
}

export function useDesk(): DeskView {
  const { desk } = useApp();
  return useSyncExternalStore(desk.subscribe, desk.getView);
}

export function useStatus(): FieldStatus {
  const { status } = useApp().desk.core;
  return useSyncExternalStore(status.subscribe, status.getSnapshot);
}

export function useOnline(): boolean {
  const { phone } = useApp();
  return useSyncExternalStore(phone.onNetwork, phone.isOnline);
}

export function useFeel(): (feeling: Feeling) => void {
  const { phone, preferences } = useApp();
  return useCallback((feeling) => phone.feel(feeling, preferences), [phone, preferences]);
}

/** Made with the form and kept until the form is done, so that trying again writes one record. */
export function useKey(): { readonly key: () => string; readonly renew: () => void } {
  const { desk } = useApp();
  const current = useRef<string | null>(null);
  return {
    key: () => (current.current ??= desk.newKey()),
    renew: () => {
      current.current = null;
    },
  };
}

/** From opening a stop until it is done. The page that shows the stop calls this, and nothing else. */
export function useStop(isOpen: boolean): void {
  const { phone } = useApp();
  useEffect(() => (isOpen ? phone.position.watchAtStop() : undefined), [phone, isOpen]);
}

/** Null while nobody can say, and when there is none. Then no screen offers to call the person. */
export function useNumberToCall(parcelId: string): string | null {
  const { desk } = useApp();
  const [number, setNumber] = useState<string | null>(null);
  useEffect(() => {
    let isHere = true;
    void numberToCall({ desk }, parcelId).then((found) => isHere && setNumber(found));
    return () => {
      isHere = false;
    };
  }, [desk, parcelId]);
  return number;
}

const PATIENCE_MS = 5_000;

/** Where the phone is now, or null. It is asked only when the rider allowed it, and never waits long. */
export async function positionNow(phone: Phone): Promise<Position | null> {
  if ((await phone.position.permission()) !== "ALLOWED") return null;
  const tooLong = new Promise<null>((resolve) => setTimeout(() => resolve(null), PATIENCE_MS));
  return Promise.race([phone.position.read().catch(() => null), tooLong]);
}
