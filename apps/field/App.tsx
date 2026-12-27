import { SafeAreaProvider } from "react-native-safe-area-context";

import app from "./app.json";
import { Root } from "./src/rider/Root";
import { expoKeyStore } from "./src/offline/adapters/expoKeyStore";
import { expoPairingMarker } from "./src/offline/adapters/expoFiles";
import { expoRandom } from "./src/offline/adapters/expoRandom";
import { openFieldStore } from "./src/offline/adapters/openFieldStore";
import { systemClock, systemTimer } from "./src/offline/adapters/system";
import { softwareSigningKeys } from "./src/offline/softwareSigningKeys";
import { expoPhone } from "./src/phone/expo/expoPhone";
import { serverAddress } from "./src/server/address";
import { notYetAvailable } from "./src/work/notYetAvailable";

const supportNumber = process.env.EXPO_PUBLIC_SUPPORT_PHONE ?? "";

const environment = {
  phone: expoPhone(),
  keys: expoKeyStore,
  signingKeys: softwareSigningKeys(expoKeyStore, expoRandom),
  marker: expoPairingMarker,
  openStore: () => openFieldStore(expoKeyStore, expoRandom),
  clock: systemClock,
  timer: systemTimer,
  random: expoRandom,
  address: serverAddress(process.env.EXPO_PUBLIC_API_URL, __DEV__),
  fetch: globalThis.fetch,
  server: notYetAvailable,
  version: app.expo.version,
  supportNumber: supportNumber === "" ? null : supportNumber,
};

export default function App() {
  return (
    <SafeAreaProvider>
      <Root environment={environment} />
    </SafeAreaProvider>
  );
}
