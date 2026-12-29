import * as Location from "expo-location";
import { AppState } from "react-native";

import type { Position } from "../../offline/wire/payloads";

const FRESH_MS = 60_000;
const DEGREES = 10_000_000;

/** In memory only, and only while a stop is open on the screen. */
let latest: Location.LocationObject | null = null;

function wireForm({ coords }: Location.LocationObject): Position {
  return {
    lat_e7: Math.round(coords.latitude * DEGREES),
    lon_e7: Math.round(coords.longitude * DEGREES),
    accuracy_m: Math.max(0, Math.round(coords.accuracy ?? 0)),
  };
}

/**
 * Lets the phone find its place while the rider looks at one stop, so that the arrival does not
 * have to wait. It ends with the stop and rests while the app is not in front. There is no service
 * and no permission for the background, so between two stops nothing can read a position.
 */
export function watchAtStop(): () => void {
  let isOver = false;
  let watch: Location.LocationSubscription | null = null;
  const rest = () => {
    watch?.remove();
    watch = null;
  };
  const look = async () => {
    const { granted } = await Location.getForegroundPermissionsAsync();
    if (!granted || isOver || watch !== null || AppState.currentState !== "active") return;
    const started = await Location.watchPositionAsync(
      { accuracy: Location.Accuracy.High, timeInterval: 5_000, distanceInterval: 0 },
      (found) => {
        if (!isOver) latest = found;
      },
    );
    if (isOver || AppState.currentState !== "active" || watch !== null) started.remove();
    else watch = started;
  };
  const front = AppState.addEventListener("change", (state) => {
    if (state === "active") void look().catch(() => undefined);
    else rest();
  });
  void look().catch(() => undefined);
  return () => {
    isOver = true;
    latest = null;
    front.remove();
    rest();
  };
}

export async function readPosition(): Promise<Position | null> {
  if (latest !== null && Date.now() - latest.timestamp < FRESH_MS) return wireForm(latest);
  return wireForm(await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High }));
}
