export type Method = "GET" | "POST" | "PUT" | "PATCH";

/** What the proxy does with the session cookie around a call. */
export type SessionEffect = "uses" | "starts" | "ends" | "none";

export interface UpstreamRoute {
  method: Method;
  /** Segments of the API path. `:id` stands for one UUID. */
  path: string;
  query: readonly string[];
  session: SessionEffect;
  /** Answers for the person, whichever organisation is open. Everything else is about that one. */
  isPersonal: boolean;
}

/** The API never refuses these for the organisation a page shows either. */
const PERSONAL = ["/sign-in", "/session", "/account", "/invitations"] as const;

function isPersonal(method: Method, path: string): boolean {
  const isJoining = method === "POST" && path === "/organisations";
  return isJoining || PERSONAL.some((start) => path === start || path.startsWith(`${start}/`));
}

const paging = ["limit", "cursor"] as const;
const measures = ["length_mm", "width_mm", "height_mm", "weight_g"] as const;

function read(path: string, query: readonly string[] = []): UpstreamRoute {
  return {
    method: "GET",
    path,
    query,
    session: "uses",
    isPersonal: isPersonal("GET", path),
  };
}

function write(
  method: Exclude<Method, "GET">,
  path: string,
  session: SessionEffect = "uses",
): UpstreamRoute {
  return { method, path, query: [], session, isPersonal: isPersonal(method, path) };
}

/** Everything the browser can reach through this server. A path that is not here is not forwarded. */
export const upstreamRoutes: readonly UpstreamRoute[] = [
  write("POST", "/sign-in/password", "starts"),
  write("POST", "/sign-in/code", "starts"),
  write("POST", "/sign-in/code-requests", "none"),
  read("/session"),
  write("PUT", "/session/organisation"),
  write("POST", "/session/sign-out", "ends"),
  write("POST", "/session/sign-out-everywhere", "ends"),
  write("PUT", "/account/password-sign-in", "ends"),
  write("POST", "/invitations/:id/accept"),
  write("POST", "/invitations/:id/decline"),
  write("POST", "/organisations"),
  read("/organisations/:id"),
  write("PATCH", "/organisations/:id"),
  read("/organisations/:id/members", paging),
  write("POST", "/organisations/:id/members"),
  write("PUT", "/organisations/:id/members/:id/role"),
  write("POST", "/organisations/:id/members/:id/remove"),
  read("/parcels", [
    ...paging,
    "search",
    "status",
    "destination_kind",
    "booked_from",
    "booked_before",
    "needs_attention",
  ]),
  write("POST", "/parcels"),
  read("/parcels/:id"),
  write("POST", "/parcels/:id/cancel"),
  write("POST", "/parcels/:id/return"),
  write("POST", "/parcels/:id/place"),
  write("POST", "/parcels/:id/buyer-links"),
  read("/parcels/:id/case"),
  read("/parcels/:id/case/photos/:id"),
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
  read("/quotes", ["from_area", "to_area", "location_id", ...measures]),
];

export const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function matches(pattern: string, path: string): boolean {
  const wanted = pattern.split("/");
  const given = path.split("/");
  return (
    wanted.length === given.length &&
    wanted.every((part, index) => {
      const value = given[index] ?? "";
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
