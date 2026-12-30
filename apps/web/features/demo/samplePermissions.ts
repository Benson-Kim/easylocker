import type { MenuPermission } from "../../lib/navigation/entries";
import type { RoleKey } from "../../lib/navigation/roles";

const seller = [
  "parcels.read",
  "parcels.book",
  "parcels.return",
  "pay_on_delivery.answer",
  "recipients.read",
  "notifications.read",
] as const;

/** Stands in for the session's permission list. */
export const samplePermissions: Record<RoleKey, readonly (MenuPermission | "users.manage")[]> = {
  seller_admin: [
    ...seller,
    "seller_money.read",
    "organisations.update",
    "users.read",
    "users.manage",
  ],
  seller_staff: seller,
  carrier_dispatcher: [
    "manifests.dispatch",
    "parcels.read",
    "riders.read",
    "vehicles.read",
    "notifications.read",
  ],
  operations: [
    "custody_exceptions.read",
    "parcels.read",
    "locations.read",
    "dashboard.read",
    "manifests.read",
    "notifications.read",
    "organisations.update",
  ],
  support: ["cases.read", "parcels.read", "claims.read", "notifications.read"],
  finance: [
    "payments.read",
    "refunds.read",
    "invoices.read",
    "statements.read",
    "claims.read",
    "contracts.read",
    "notifications.read",
  ],
  system_admin: [
    "users.read",
    "compliance.read",
    "audit.read",
    "settings.read",
    "notifications.read",
    "organisations.update",
  ],
  maintenance: ["locations.read", "notifications.read"],
  rider: ["notifications.read"],
  point_staff: ["notifications.read"],
};
