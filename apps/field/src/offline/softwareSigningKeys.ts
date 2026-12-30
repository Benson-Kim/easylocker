import { fromHex, SEED_BYTES, softwareKey, toHex } from "./crypto";
import type { RandomSource, SecureKeyStore, SigningKeys } from "./ports";
import { HEX_32_BYTES } from "./wire/shape";

const SIGNING_SEED = "signing_seed";
const ALGORITHM = "ed25519";

/** An Ed25519 key kept in the secure key store and used in app memory. */
export function softwareSigningKeys(keys: SecureKeyStore, random: RandomSource): SigningKeys {
  return {
    find: async () => {
      const seed = await keys.read(SIGNING_SEED);
      const isUsable = seed !== null && HEX_32_BYTES.test(seed);
      return isUsable ? softwareKey(ALGORITHM, fromHex(seed)) : null;
    },
    create: async () => {
      const seed = random.bytes(SEED_BYTES);
      await keys.write(SIGNING_SEED, toHex(seed));
      return softwareKey(ALGORITHM, seed);
    },
    remove: () => keys.remove(SIGNING_SEED),
  };
}
