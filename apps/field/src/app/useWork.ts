import { createContext, useCallback, useContext, useRef, useSyncExternalStore } from "react";

import type { Clock } from "../offline/ports";
import type { FieldStatus } from "../offline/statusFeed";
import type { Position } from "../offline/wire/payloads";
import type { CommonRoute } from "../navigation/stack";
import type { Feeling, Phone } from "../phone/ports";
import type { Preferences } from "../screens/me";
import { type RecordState, worstOf } from "../work/recordState";
import type { WorkDesk, WorkView } from "./desk";

export interface Go<Route> {
  readonly open: (route: Route) => void;
  readonly swap: (route: Route) => void;
  readonly back: () => void;
  readonly home: () => void;
}

export interface WorkValue<Desk, Route> {
  readonly desk: Desk;
  readonly phone: Phone;
  readonly clock: Clock;
  readonly go: Go<Route>;
  readonly preferences: Preferences;
  readonly changePreferences: (preferences: Preferences) => void;
  readonly supportNumber: string | null;
  readonly version: string;
  readonly signOut: () => Promise<void>;
  readonly noticeReadAtMs: number | null;
}

/** Riders and shops each put their own desk in here, and read it back by their own hook. */
export const WorkContext = createContext<unknown>(null);

export function useWork<Desk = WorkDesk, Route = CommonRoute>(): WorkValue<Desk, Route> {
  const value = useContext(WorkContext);
  if (value === null) throw new Error("this screen needs a paired phone");
  return value as WorkValue<Desk, Route>;
}

export function useView(): WorkView {
  const { desk } = useWork();
  return useSyncExternalStore(desk.subscribe, desk.getView);
}

export function useStatus(): FieldStatus {
  const { status } = useWork().desk.core;
  return useSyncExternalStore(status.subscribe, status.getSnapshot);
}

/** What the server said about the last records of these parcels: the worst of it. */
export function useAnswer(parcelIds: readonly string[]): RecordState {
  const { answers, notSent } = useView();
  const known = parcelIds.flatMap((parcelId) => answers.get(parcelId) ?? []);
  return worstOf(known) ?? (notSent === 0 ? "SENT" : "WAITING");
}

export function useOnline(): boolean {
  const { phone } = useWork();
  return useSyncExternalStore(phone.onNetwork, phone.isOnline);
}

export function useFeel(): (feeling: Feeling) => void {
  const { phone, preferences } = useWork();
  return useCallback((feeling) => phone.feel(feeling, preferences), [phone, preferences]);
}

/** Made with the form and kept until the form is done, so that trying again writes one record. */
export function useKey(): { readonly key: () => string; readonly renew: () => void } {
  const { desk } = useWork();
  const current = useRef<string | null>(null);
  return {
    key: () => (current.current ??= desk.newKey()),
    renew: () => {
      current.current = null;
    },
  };
}

const PATIENCE_MS = 5_000;

/** Where the phone is now, or null. It is asked only when the rider allowed it, and never waits long. */
export async function positionNow(phone: Phone): Promise<Position | null> {
  if ((await phone.position.permission()) !== "ALLOWED") return null;
  const tooLong = new Promise<null>((resolve) => setTimeout(() => resolve(null), PATIENCE_MS));
  return Promise.race([phone.position.read().catch(() => null), tooLong]);
}
