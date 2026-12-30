export type Method = "GET" | "POST" | "PUT" | "PATCH";

/** What the proxy does with the session cookie around a call. */
export type SessionEffect = "uses" | "starts" | "ends" | "none";

export interface UpstreamRoute {
  method: Method;
  /** Segments of the API path. `:id` stands for one UUID and `:setting` for one setting. */
  path: string;
  query: readonly string[];
  session: SessionEffect;
}

const paging = ["limit", "cursor"] as const;
const measures = ["length_mm", "width_mm", "height_mm", "weight_g"] as const;

function read(path: string, query: readonly string[] = []): UpstreamRoute {
  return { method: "GET", path, query, session: "uses" };
}

function write(
  method: Exclude<Method, "GET">,
  path: string,
  session: SessionEffect = "uses",
): UpstreamRoute {
  return { method, path, query: [], session };
}

/** Everything the browser can reach through this server. A path that is not here is not forwarded. */
export const upstreamRoutes: readonly UpstreamRoute[] = [
  write("POST", "/sign-in/password", "starts"),
  write("POST", "/sign-in/code", "starts"),
  write("POST", "/sign-in/code-requests", "none"),
  read("/session"),
  write("PUT", "/session/organisation"),
  write("POST", "/session/sign-out", "ends"),
  write("POST", "/invitations/:id/accept"),
  write("POST", "/invitations/:id/decline"),
  write("PUT", "/account/password-sign-in", "ends"),
  write("POST", "/organisations"),
  read("/organisations/:id"),
  read("/parcels", [
    ...paging,
    "search",
    "status",
    "destination_kind",
    "booked_from",
    "booked_before",
    "needs_attention",
    "held_by_rider",
  ]),
  write("POST", "/parcels"),
  read("/parcels/:id"),
  read("/parcels/:id/recipient-contact"),
  write("POST", "/parcels/:id/cancel"),
  write("POST", "/parcels/:id/return"),
  write("POST", "/parcels/:id/return/not-asked"),
  write("POST", "/parcels/:id/place"),
  read("/parcels/:id/our-word"),
  write("POST", "/parcels/:id/not-received"),
  write("POST", "/parcels/:id/recipient-phone"),
  read("/parcels/:id/recipient-phone-changes"),
  write("POST", "/parcels/:id/recipient-phone-changes"),
  read("/parcels/:id/recipient-phone-changes/:id/numbers"),
  read("/recipient-phone-changes/:id"),
  write("POST", "/recipient-phone-changes/:id/seller-answer"),
  write("POST", "/recipient-phone-changes/:id/start"),
  write("POST", "/recipient-phone-changes/:id/stop"),
  write("POST", "/recipient-phone-changes/:id/decide"),
  write("POST", "/parcels/:id/rider"),
  read("/pay-on-delivery", [...paging, "status"]),
  read("/pay-on-delivery/till"),
  write("PUT", "/pay-on-delivery/till"),
  write("POST", "/pay-on-delivery/:id/confirm"),
  write("POST", "/pay-on-delivery/:id/dispute"),
  write("POST", "/pay-on-delivery/:id/waive"),
  read("/areas"),
  read("/refused-goods"),
  read("/collection-address"),
  write("PUT", "/collection-address"),
  read("/recipients", [...paging, "search"]),
  write("POST", "/recipients"),
  read("/recipients/:id"),
  write("PATCH", "/recipients/:id"),
  write("POST", "/addresses"),
  read("/destinations", [...paging, "kind", "area", "open_now", ...measures]),
  read("/parcels/:id/access-grants", paging),
  write("POST", "/access-grants/:id/resend"),
  write("POST", "/access-grants/:id/replace"),
  read("/custody-exceptions", [
    ...paging,
    "status",
    "kind",
    "device_id",
    "parcel_id",
    "reviewer_id",
    "nobody_on_it",
    "sort",
  ]),
  read("/custody-exceptions/counts"),
  read("/custody-exceptions/people"),
  read("/custody-exceptions/:id"),
  read("/custody-exceptions/:id/calls"),
  write("POST", "/custody-exceptions/:id/review"),
  write("POST", "/custody-exceptions/:id/escalate"),
  write("POST", "/custody-exceptions/:id/hand-over"),
  write("POST", "/custody-exceptions/:id/put-down"),
  write("POST", "/custody-exceptions/:id/resolve"),
  write("POST", "/custody-corrections"),
  read("/custody-corrections/:id"),
  write("POST", "/custody-corrections/:id/apply"),
  write("POST", "/custody-corrections/:id/objection"),
  read("/account/corrections", paging),
  read("/approvals", [...paging, "status", "kind"]),
  write("POST", "/approvals"),
  read("/approvals/:id"),
  write("POST", "/approvals/:id/approve"),
  write("POST", "/approvals/:id/decline"),
  read("/activation-requests", [...paging, "status", "location_id"]),
  read("/activation-requests/:id"),
  write("POST", "/activation-requests/:id/approve"),
  write("POST", "/activation-requests/:id/decline"),
  read("/sellers", [...paging, "status"]),
  read("/sellers/:id"),
  write("POST", "/sellers/:id/approve"),
  write("POST", "/sellers/:id/reject"),
  write("POST", "/sellers/:id/suspend"),
  write("POST", "/sellers/:id/reinstate"),
  write("POST", "/sellers/:id/documents/:id/accept"),
  write("POST", "/sellers/:id/documents/:id/reject"),
  read("/seller-limits/:id"),
  read("/locations", [...paging, "kind", "status", "area", "open_now"]),
  write("POST", "/locations"),
  read("/locations/:id"),
  read("/locations/:id/occupancy"),
  read("/locations/:id/holds", paging),
  read("/locations/:id/opening-hours"),
  write("PUT", "/locations/:id/opening-hours"),
  read("/locations/:id/terms"),
  write("PUT", "/locations/:id/terms"),
  write("POST", "/locations/:id/activate"),
  write("POST", "/locations/:id/activation-requests"),
  write("POST", "/locations/:id/drain"),
  write("POST", "/locations/:id/report-fault"),
  write("POST", "/locations/:id/clear-fault"),
  read("/devices", [...paging, "kind", "status", "flagged", "silent_hours"]),
  read("/devices/:id"),
  write("POST", "/devices/:id/approve"),
  write("POST", "/devices/:id/suspend"),
  write("POST", "/devices/:id/reactivate"),
  write("POST", "/devices/:id/revoke"),
  write("POST", "/devices/:id/close-gap"),
  read("/settings", ["location_id"]),
  read("/settings/:setting", ["location_id"]),
  read("/settings/:setting/history", [...paging, "location_id"]),
  write("PUT", "/settings/:setting"),
  read("/organisations/:id/members", paging),
  write("POST", "/organisations/:id/members"),
  write("POST", "/organisations/:id/members/:id/remove"),
  read("/staff-conflicts", paging),
  read("/staff", [...paging, "search", "role", "state"]),
  read("/staff/:id"),
  read("/staff/:id/history", paging),
  read("/staff-teams"),
  read("/staff-requests", [...paging, "status"]),
  write("POST", "/staff-requests"),
  read("/staff-requests/:id"),
  write("POST", "/staff-requests/:id/approve"),
  write("POST", "/staff-requests/:id/decline"),
  read("/staff-notices", [...paging, "seen"]),
  write("POST", "/staff-notices/:id/seen"),
  read("/setting-requests", [...paging, "status"]),
  write("POST", "/setting-requests"),
  read("/setting-requests/:id"),
  write("POST", "/setting-requests/:id/approve"),
  write("POST", "/setting-requests/:id/decline"),
  read("/quotes", ["from_area", "to_area", "location_id", ...measures]),
];

const SETTING = /^[a-z_]{1,40}\.[a-z_]{1,40}$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function matches(pattern: string, path: string): boolean {
  const wanted = pattern.split("/");
  const given = path.split("/");
  return (
    wanted.length === given.length &&
    wanted.every((part, index) => {
      const value = given[index] ?? "";
      if (part === ":setting") return SETTING.test(value);
      return part === ":id" ? UUID.test(value) : part === value;
    })
  );
}

export function findRoute(method: string, path: string): UpstreamRoute | null {
  return (
    upstreamRoutes.find((route) => route.method === method && matches(route.path, path)) ?? null
  );
}

export function hasOnlyKnownQuery(route: UpstreamRoute, query: URLSearchParams): boolean {
  return [...query.keys()].every((name) => route.query.includes(name));
}
