import { signerFrom } from "../offline/crypto";
import { OfflineError } from "../offline/errors";
import {
  beginPairing,
  completePairing,
  type PairingParts,
  type Registration,
} from "../offline/pairing";
import { SIGNATURE_HEADER, signRequest } from "../offline/wire/deviceRequest";
import { type ApiClient, bytesOf } from "./apiClient";

export type PairAnswer =
  | { readonly state: "PAIRED" }
  | { readonly state: "NO_NETWORK" }
  /** The phone could not keep what it needs, most often because it is full. */
  | { readonly state: "NOT_SAVED" }
  | { readonly state: "UNSENT" }
  | { readonly state: "SIGN_IN_AGAIN" }
  | { readonly state: "BROKEN"; readonly reference: string | null };

export interface PhoneFacts {
  readonly appVersion: string;
  readonly model: string | null;
  /** The shop this phone will speak for. Left out for a rider. */
  readonly locationId?: string;
}

/**
 * Asks the server to know this phone, and stores the answer. Every step can be repeated: the key
 * stays the same until pairing is done, and the server gives the same key the same device.
 */
export async function pairPhone(
  parts: PairingParts,
  api: ApiClient,
  facts: PhoneFacts,
  idempotencyKey: string,
): Promise<PairAnswer> {
  try {
    const request = await beginPairing(parts);
    const key = await parts.signingKeys.find();
    if (key === null) return { state: "NOT_SAVED" };
    const body = bytesOf({ ...request, kind: "field_phone", ...facts });
    const signature = await signRequest("pair", body, signerFrom(key));
    const headers = { [SIGNATURE_HEADER]: signature };
    const answer = await api.send({
      method: "POST",
      path: "/devices",
      body,
      idempotencyKey,
      headers,
    });
    if (answer.state === "NO_ANSWER") return { state: "NO_NETWORK" };
    if (answer.state === "PROBLEM") {
      const { status, reference } = answer.problem;
      return status === 401 ? { state: "SIGN_IN_AGAIN" } : { state: "BROKEN", reference };
    }
    await completePairing(parts, answer.body as Registration);
    return { state: "PAIRED" };
  } catch (error) {
    if (!(error instanceof OfflineError)) throw error;
    if (error.code === "UNSENT_EVENTS") return { state: "UNSENT" };
    if (error.code === "ALREADY_PAIRED") return { state: "PAIRED" };
    if (error.code === "NOT_PAIRED") return { state: "BROKEN", reference: null };
    return { state: "NOT_SAVED" };
  }
}
