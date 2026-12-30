import type { Clock } from "../../lib/clock/ClockProvider";
import { deviceDrafts } from "../booking/draftStorage";
import type { DraftStore } from "../booking/drafts";

export function openDeviceDrafts(clock: Clock): DraftStore {
  return deviceDrafts(
    () => window.localStorage,
    typeof window === "undefined" ? new EventTarget() : window,
    clock,
  );
}
