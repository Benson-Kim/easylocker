import { useMemo, useState } from "react";
import { SafeAreaProvider } from "react-native-safe-area-context";

import app from "../app.json";
import { expoPairingMarker, expoTextFile } from "../src/offline/adapters/expoFiles";
import { expoKeyStore } from "../src/offline/adapters/expoKeyStore";
import { expoRandom } from "../src/offline/adapters/expoRandom";
import { openFieldStore } from "../src/offline/adapters/openFieldStore";
import { systemClock, systemTimer } from "../src/offline/adapters/system";
import type { DurableStore } from "../src/offline/ports";
import { softwareSigningKeys } from "../src/offline/softwareSigningKeys";
import { expoPhone } from "../src/phone/expo/expoPhone";
import { type Environment, Root } from "../src/rider/Root";
import { Mark } from "./Mark";
import { demoPhone } from "./phone";
import { DemoServer } from "./server";
import { startAgain } from "./startAgain";

const server = new DemoServer(systemClock, expoTextFile("demo-server.json"));
const { phone, show } = demoPhone(expoPhone());
const signingKeys = softwareSigningKeys(expoKeyStore, expoRandom);
let store: DurableStore | null = null;

async function openStore() {
  const opening = await openFieldStore(expoKeyStore, expoRandom);
  if (opening.state === "OPEN") store = opening.store;
  return opening;
}

/** The real screens, store, keys, camera and position, with a made-up server in the same app. */
export function DemoApp() {
  const [round, setRound] = useState(0);
  const environment = useMemo(
    (): Environment => ({
      phone,
      keys: expoKeyStore,
      signingKeys,
      marker: expoPairingMarker,
      openStore,
      clock: systemClock,
      timer: systemTimer,
      random: expoRandom,
      address: "https://demo.invalid",
      fetch: server.fetch,
      server: server.work,
      version: `${app.expo.version} demo`,
      supportNumber: null,
      mark: (
        <Mark
          onShow={show}
          onStartAgain={async () => {
            if (store !== null) {
              const marker = expoPairingMarker;
              await startAgain({ keys: expoKeyStore, signingKeys, marker, store }, systemClock);
            }
            await server.startAgain();
            setRound((now) => now + 1);
          }}
        />
      ),
    }),
    [],
  );
  return (
    <SafeAreaProvider>
      <Root key={round} environment={environment} />
    </SafeAreaProvider>
  );
}
