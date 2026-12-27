import type { ApiClient } from "../../lib/api/client";
import { problemsAdapter } from "../problems/adapter";

/** Problems with what this person may read beside them. */
export const problemsFor = (api: ApiClient, permissions: readonly string[]) =>
  problemsAdapter(api, {
    seesParcels: permissions.includes("parcels.read"),
    seesDevices: permissions.includes("devices.read"),
    seesPlaces: permissions.includes("locations.read"),
    seesApprovals: permissions.includes("approvals.decide"),
  });
