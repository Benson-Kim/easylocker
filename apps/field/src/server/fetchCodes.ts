import type { GrantVault } from "../offline/grantVault";
import type { Signer } from "../offline/ports";
import { SIGNATURE_HEADER, signRequest } from "../offline/wire/deviceRequest";
import type { AppRecords } from "../work/appRecords";
import { type ApiClient, bytesOf } from "./apiClient";

export interface KnownParcel {
  readonly parcelId: string;
  readonly trackingNumber: string;
}

interface CodesForDevice {
  readonly batches: readonly unknown[];
  readonly parcels: readonly { readonly parcel_id: string; readonly tracking_number: string }[];
}

export type CodesAnswer =
  | "UP_TO_DATE"
  | "NO_NETWORK"
  /** This server cannot send codes to phones yet. */
  | "NOT_AVAILABLE"
  | "REFUSED";

const MOST_ROUNDS = 50;

/**
 * Gets the checks for the codes this phone will meet, before it needs them without network. The
 * number it sends back is what confirms the last message, so it asks until nothing comes.
 */
export async function fetchCodes(options: {
  readonly api: ApiClient;
  readonly deviceId: string;
  readonly signer: Signer;
  readonly grants: GrantVault;
  readonly records: AppRecords;
}): Promise<CodesAnswer> {
  const { api, deviceId, signer, grants, records } = options;
  for (let round = 0; round < MOST_ROUNDS; round += 1) {
    const heldThrough = await grants.heldThrough();
    const body = bytesOf({ device_id: deviceId, held_through: heldThrough });
    const headers = { [SIGNATURE_HEADER]: await signRequest("grants", body, signer) };
    const path = "/device-grants";
    const answer = await api.send({ method: "POST", path, body, headers, isAnonymous: true });
    if (answer.state === "NO_ANSWER") return "NO_NETWORK";
    if (answer.state === "PROBLEM") {
      const isMissing = answer.problem.status === 404 || answer.problem.status === 405;
      return isMissing ? "NOT_AVAILABLE" : "REFUSED";
    }
    const { batches, parcels } = answer.body as CodesForDevice;
    if (batches.length === 0) return "UP_TO_DATE";
    await records.within(async (tx) => {
      for (const { parcel_id: parcelId, tracking_number: trackingNumber } of parcels) {
        const known: KnownParcel = { parcelId, trackingNumber };
        await tx.put("app_parcels", parcelId, JSON.stringify(known));
      }
    });
    for (const batch of batches) await grants.accept(batch);
    if ((await grants.heldThrough()) <= heldThrough) return "REFUSED";
  }
  return "UP_TO_DATE";
}
