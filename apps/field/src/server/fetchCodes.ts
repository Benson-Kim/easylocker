import type { CodesForDevice } from "@easylocker/contracts";

import type { GrantVault } from "../offline/grantVault";
import type { Signer } from "../offline/ports";
import { SIGNATURE_HEADER, signRequest } from "../offline/wire/deviceRequest";
import type { AppRecords } from "../work/appRecords";
import { type ApiClient, question } from "./apiClient";

export interface KnownParcel {
  readonly parcelId: string;
  readonly trackingNumber: string;
}

export type CodesAnswer =
  | "UP_TO_DATE"
  | "NO_NETWORK"
  /** This server cannot send codes to phones yet. */
  | "NOT_AVAILABLE"
  | "REFUSED";

const MOST_ROUNDS = 50;
export const MUST_STAY = "must_stay";

/** The whole list each time, so that a parcel may go again as soon as it is no longer named. */
function keepWhatStays(
  records: AppRecords,
  stays: CodesForDevice["must_stay"] | undefined,
): Promise<void> {
  const parcels = (stays ?? []).map(
    ({ parcel_id: parcelId, tracking_number: trackingNumber }): KnownParcel => ({
      parcelId,
      trackingNumber,
    }),
  );
  return records.write("app_state", MUST_STAY, { parcels });
}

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
    const asked = question("POST /device-grants", {
      device_id: deviceId,
      held_through: heldThrough,
    });
    const headers = { [SIGNATURE_HEADER]: await signRequest("grants", asked.body, signer) };
    const answer = await api.send({ ...asked, headers, isAnonymous: true });
    if (answer.state === "NO_ANSWER") return "NO_NETWORK";
    if (answer.state === "PROBLEM") {
      const isMissing = answer.problem.status === 404 || answer.problem.status === 405;
      return isMissing ? "NOT_AVAILABLE" : "REFUSED";
    }
    const { batches, parcels, must_stay: stays } = answer.body;
    await keepWhatStays(records, stays);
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
