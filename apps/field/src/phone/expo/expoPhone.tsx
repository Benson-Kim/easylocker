import { createAudioPlayer, setAudioModeAsync } from "expo-audio";
import * as Battery from "expo-battery";
import { Camera, CameraView } from "expo-camera";
import * as Location from "expo-location";
import * as Network from "expo-network";
import { allowScreenCaptureAsync, preventScreenCaptureAsync } from "expo-screen-capture";
import { AppState, Linking, Vibration } from "react-native";

import again from "../../../assets/sounds/again.wav";
import right from "../../../assets/sounds/right.wav";
import wrong from "../../../assets/sounds/wrong.wav";
import type { Feeling, Permission, Phone, ScannerProps } from "../ports";
import { endShiftLocation, readPosition, startShiftLocation } from "./shiftLocation";

interface Answered {
  readonly granted: boolean;
  readonly canAskAgain: boolean;
}

const permissionOf = ({ granted, canAskAgain }: Answered): Permission =>
  granted ? "ALLOWED" : canAskAgain ? "ASK" : "BLOCKED";

const WHOLE_SCREEN = { flex: 1 } as const;
const LABEL = { barcodeTypes: ["qr"] } as const;

function Scanner({ isLit, onCode, onBroken }: ScannerProps) {
  return (
    <CameraView
      style={WHOLE_SCREEN}
      facing="back"
      enableTorch={isLit}
      barcodeScannerSettings={{ barcodeTypes: [...LABEL.barcodeTypes] }}
      onBarcodeScanned={({ data }) => onCode(data)}
      onMountError={onBroken}
    />
  );
}

const sounds: Readonly<Record<Feeling, number>> = {
  RIGHT: right,
  WRONG: wrong,
  AGAIN: again,
};
const shakes: Readonly<Record<Feeling, number[]>> = {
  RIGHT: [0, 120],
  WRONG: [0, 200, 120, 200],
  AGAIN: [0, 60, 80, 60],
};
const players = new Map<Feeling, ReturnType<typeof createAudioPlayer>>();

function play(feeling: Feeling): void {
  let player = players.get(feeling);
  if (player === undefined) {
    player = createAudioPlayer(sounds[feeling]);
    players.set(feeling, player);
  }
  void player.seekTo(0);
  player.play();
}

let isOnline = true;
const networkListeners = new Set<(isOnline: boolean) => void>();

/** Connected is not the same as reaching our server; a failed sync says that. */
function heard({ isConnected, isInternetReachable }: Network.NetworkState): void {
  const now = (isConnected ?? false) && isInternetReachable !== false;
  if (now === isOnline) return;
  isOnline = now;
  for (const listener of [...networkListeners]) listener(now);
}

export function expoPhone(): Phone {
  void Network.getNetworkStateAsync().then(heard, () => undefined);
  Network.addNetworkStateListener(heard);
  void setAudioModeAsync({ playsInSilentMode: false, interruptionMode: "duckOthers" }).catch(
    () => undefined,
  );
  return {
    Scanner,
    camera: {
      permission: async () => permissionOf(await Camera.getCameraPermissionsAsync()),
      ask: async () => permissionOf(await Camera.requestCameraPermissionsAsync()),
    },
    position: {
      permission: async () => permissionOf(await Location.getForegroundPermissionsAsync()),
      ask: async () => permissionOf(await Location.requestForegroundPermissionsAsync()),
      startShift: startShiftLocation,
      endShift: () => endShiftLocation().catch(() => undefined),
      read: readPosition,
    },
    feel: (feeling, { sound, vibration }) => {
      try {
        if (vibration) Vibration.vibrate(shakes[feeling]);
        if (sound) play(feeling);
      } catch {
        return;
      }
    },
    open: {
      appSettings: () => Linking.openSettings(),
      clockSettings: () => Linking.sendIntent("android.settings.DATE_SETTINGS"),
      map: async ({ name, pin }) => {
        const at = pin && `${pin.position.lat_e7 / 1e7},${pin.position.lon_e7 / 1e7}`;
        await Linking.openURL(at ? `geo:${at}?q=${at}` : `geo:0,0?q=${encodeURIComponent(name)}`);
      },
      dialler: (number) => Linking.openURL(`tel:${number.replace(/[^\d+]/g, "")}`),
    },
    guardScreen: async (isGuarded) => {
      await (isGuarded ? preventScreenCaptureAsync("code") : allowScreenCaptureAsync("code"));
    },
    battery: async () => {
      const [level, state] = [
        await Battery.getBatteryLevelAsync(),
        await Battery.getBatteryStateAsync(),
      ];
      if (level < 0) return null;
      const isCharging =
        state === Battery.BatteryState.CHARGING || state === Battery.BatteryState.FULL;
      return { percent: Math.round(level * 100), isCharging };
    },
    isOnline: () => isOnline,
    onNetwork: (changed) => {
      networkListeners.add(changed);
      return () => networkListeners.delete(changed);
    },
    onFront: (cameToFront) => {
      const listener = AppState.addEventListener("change", (state) => {
        if (state === "active") cameToFront();
      });
      return () => listener.remove();
    },
    elapsedMs: () => performance.now(),
  };
}
