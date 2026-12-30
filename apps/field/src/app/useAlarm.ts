import { useEffect, useRef, useState } from "react";

import type { ToldState } from "../screens/told";
import type { AlarmKind } from "../work/ports";
import { useKey, useOnline, useWork } from "./useWork";

/**
 * Tells a person at once, and sends every record that waits without a pause: the phone may be gone
 * in a minute. It asks again when the network is back. Null while there is nothing to tell.
 */
export function useAlarm(kind: AlarmKind | null): ToldState {
  const { desk } = useWork();
  const isOnline = useOnline();
  const { key } = useKey();
  const [told, setTold] = useState<ToldState>("TELLING");
  const isDone = useRef(false);
  const makeKey = useRef(key);
  useEffect(() => {
    if (kind === null || isDone.current) return;
    if (!isOnline) return setTold("NO_NETWORK");
    let isHere = true;
    setTold("TELLING");
    void desk.core.sync(true).catch(() => undefined);
    void desk.server.tell
      .alarm(kind, makeKey.current())
      .catch(() => ({ state: "UNKNOWN" }) as const)
      .then(({ state }) => {
        if (state === "OK") isDone.current = true;
        if (!isHere) return;
        const isNobody = state === "NOT_AVAILABLE" || state === "REFUSED";
        setTold(state === "OK" ? "TOLD" : isNobody ? "NOBODY" : "UNKNOWN");
        if (state === "NO_NETWORK") setTold("NO_NETWORK");
      });
    return () => {
      isHere = false;
    };
  }, [kind, isOnline, desk]);
  return told;
}
