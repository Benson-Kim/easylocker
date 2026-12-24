import { getRandomValues } from "expo-crypto";

import type { RandomSource } from "../ports";

export const expoRandom: RandomSource = {
  bytes: (count) => getRandomValues(new Uint8Array(count)),
};
