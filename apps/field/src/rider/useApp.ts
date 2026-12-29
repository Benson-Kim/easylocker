import { useEffect, useState, useSyncExternalStore } from "react";

import { useWork, type WorkValue } from "../app/useWork";
import type { Route } from "../navigation/stack";
import { numberToCall } from "./actions";
import type { RiderDesk, RiderView } from "./riderDesk";

export { positionNow, useAnswer, useFeel, useKey, useOnline, useStatus } from "../app/useWork";

export type AppValue = WorkValue<RiderDesk, Route>;

export const useApp = (): AppValue => useWork<RiderDesk, Route>();

export function useDesk(): RiderView {
  const { desk } = useApp();
  return useSyncExternalStore(desk.subscribe, desk.getView);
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
