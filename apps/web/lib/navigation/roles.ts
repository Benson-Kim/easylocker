import type { MessageKey, Translator } from "../i18n/translate";

const roleLabels = {
  system_admin: "role.system_admin",
  operations: "role.operations",
  support: "role.support",
  finance: "role.finance",
  maintenance: "role.maintenance",
  seller_admin: "role.seller_admin",
  seller_staff: "role.seller_staff",
  carrier_dispatcher: "role.carrier_dispatcher",
  rider: "role.rider",
  point_staff: "role.point_staff",
} as const satisfies Record<string, MessageKey>;

export type RoleKey = keyof typeof roleLabels;

export const ROLE_KEYS = Object.keys(roleLabels) as RoleKey[];

/** The roles of our own people, who sign in with a password and a code. */
export const STAFF_ROLES = [
  "system_admin",
  "operations",
  "support",
  "finance",
  "maintenance",
] as const satisfies readonly RoleKey[];

export function roleLabel(role: string): MessageKey {
  return Object.hasOwn(roleLabels, role) ? roleLabels[role as RoleKey] : "role.unknown";
}

export function roleList(roles: readonly string[], { t }: Pick<Translator, "t">): string {
  return roles.map((role) => t(roleLabel(role))).join(", ");
}
