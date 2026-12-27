import * as Location from "expo-location";
import * as TaskManager from "expo-task-manager";
import { PermissionsAndroid, Platform } from "react-native";

import type { Position } from "../../offline/wire/payloads";

const TASK = "shift-location";
const FRESH_MS = 60_000;
const ANDROID_WITH_NOTIFICATION_PERMISSION = 33;
const DEGREES = 10_000_000;

let latest: Location.LocationObject | null = null;

/** Keeps one position in memory, so that an arrival does not have to wait. Nothing is stored. */
TaskManager.defineTask<{ locations: Location.LocationObject[] }>(TASK, async ({ data }) => {
  latest = data?.locations.at(-1) ?? latest;
});

function wireForm({ coords }: Location.LocationObject): Position {
  return {
    lat_e7: Math.round(coords.latitude * DEGREES),
    lon_e7: Math.round(coords.longitude * DEGREES),
    accuracy_m: Math.max(0, Math.round(coords.accuracy ?? 0)),
  };
}

/** A foreground service with its notification. It needs no background-location permission. */
export async function startShiftLocation(words: { readonly title: string; readonly line: string }) {
  if (
    Platform.OS === "android" &&
    Number(Platform.Version) >= ANDROID_WITH_NOTIFICATION_PERMISSION
  ) {
    await PermissionsAndroid.request("android.permission.POST_NOTIFICATIONS").catch(() => null);
  }
  await Location.startLocationUpdatesAsync(TASK, {
    accuracy: Location.Accuracy.Balanced,
    timeInterval: 30_000,
    distanceInterval: 25,
    foregroundService: {
      notificationTitle: words.title,
      notificationBody: words.line,
      killServiceOnDestroy: true,
    },
  });
  return true;
}

export async function endShiftLocation(): Promise<void> {
  latest = null;
  if (await Location.hasStartedLocationUpdatesAsync(TASK)) {
    await Location.stopLocationUpdatesAsync(TASK);
  }
}

export async function readPosition(): Promise<Position | null> {
  if (latest !== null && Date.now() - latest.timestamp < FRESH_MS) return wireForm(latest);
  const known = await Location.getLastKnownPositionAsync({ maxAge: FRESH_MS });
  if (known !== null) return wireForm(known);
  return wireForm(await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High }));
}
