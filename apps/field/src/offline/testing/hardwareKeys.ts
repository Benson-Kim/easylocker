import { p256 } from "@noble/curves/nist.js";

import { softwareKey } from "../crypto";
import type { KeyProtection, SigningKey, SigningKeys } from "../ports";
import { seedOf } from "./fakes";

/** Stands in for the Android Keystore: P-256, DER, always the high `s`, and faults on demand. */
export class FakeHardwareKeys implements SigningKeys {
  /** Each entry replaces the next good signature. */
  readonly faults: Uint8Array[] = [];
  signatures = 0;
  private made = 0;
  private current: SigningKey | null = null;

  constructor(private readonly protection: KeyProtection) {}

  async find(): Promise<SigningKey | null> {
    return this.current;
  }

  async create(): Promise<SigningKey> {
    this.made += 1;
    const key = softwareKey("p256", seedOf(100 + this.made));
    const { alg, publicKey } = key;
    this.current = {
      alg,
      publicKey,
      protection: this.protection,
      sign: async (message) => {
        this.signatures += 1;
        return this.faults.shift() ?? withHighS(await key.sign(message));
      },
    };
    return this.current;
  }

  async remove(): Promise<void> {
    this.current = null;
  }
}

export function withHighS(der: Uint8Array): Uint8Array {
  const { r, s } = p256.Signature.fromBytes(der, "der");
  const signature = new p256.Signature(r, s);
  const high = signature.hasHighS() ? signature : new p256.Signature(r, p256.Point.Fn.neg(s));
  return high.toBytes("der");
}
