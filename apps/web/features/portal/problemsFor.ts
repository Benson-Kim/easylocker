import type { ApiClient } from "../../lib/api/client";
import { problemsAdapter } from "../problems/adapter";

/** Problems with what this person may read beside them. */
export const problemsFor = (
  api: ApiClient,
  { id: organisationId, permissions }: { id: string; permissions: readonly string[] },
) =>
  problemsAdapter(api, {
    organisationId,
    seesParcels: permissions.includes("parcels.read"),
    seesDevices: permissions.includes("devices.read"),
    seesApprovals: permissions.includes("approvals.decide"),
  });
