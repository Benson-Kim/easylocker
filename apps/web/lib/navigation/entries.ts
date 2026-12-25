import type { MessageKey } from "../i18n/translate";

export interface NavigationPage {
  label: MessageKey;
  path: string;
}

export const pages = {
  home: { label: "nav.home", path: "/home" },
  problems: { label: "nav.problems", path: "/problems" },
  manifests: { label: "nav.manifests", path: "/manifests" },
  cases: { label: "nav.cases", path: "/cases" },
  parcels: { label: "nav.parcels", path: "/parcels" },
  places: { label: "nav.places", path: "/places" },
  book: { label: "nav.book", path: "/book" },
  money: { label: "nav.money", path: "/money" },
  riders: { label: "nav.riders", path: "/riders" },
  payments: { label: "nav.payments", path: "/payments" },
  refunds: { label: "nav.refunds", path: "/refunds" },
  invoices: { label: "nav.invoices", path: "/invoices" },
  users: { label: "nav.users", path: "/users" },
  compliance: { label: "nav.compliance", path: "/compliance" },
  audit: { label: "nav.audit", path: "/audit" },
  drafts: { label: "nav.drafts", path: "/drafts" },
  returns: { label: "nav.returns", path: "/returns" },
  recipients: { label: "nav.recipients", path: "/recipients" },
  vehicles: { label: "nav.vehicles", path: "/vehicles" },
  dashboard: { label: "nav.dashboard", path: "/dashboard" },
  statements: { label: "nav.statements", path: "/statements" },
  claims: { label: "nav.claims", path: "/claims" },
  contracts: { label: "nav.contracts", path: "/contracts" },
  settings: { label: "nav.settings", path: "/settings" },
  notifications: { label: "nav.notifications", path: "/notifications" },
} as const satisfies Record<string, NavigationPage>;

export type PageId = keyof typeof pages;

/**
 * The one map from menu entry to permission, in menu order. Only sellers may book, so booking also
 * opens the pages that are about booking. Manifests appears twice because
 * dispatchers work from it and operations only look things up in it; the first match wins.
 */
export const menuEntries = [
  { page: "home", permission: "parcels.book" },
  { page: "problems", permission: "custody_exceptions.read" },
  { page: "manifests", permission: "manifests.dispatch" },
  { page: "cases", permission: "cases.read" },
  { page: "parcels", permission: "parcels.read" },
  { page: "places", permission: "locations.read" },
  { page: "book", permission: "parcels.book" },
  { page: "money", permission: "seller_money.read" },
  { page: "drafts", permission: "parcels.book" },
  { page: "returns", permission: "parcels.return" },
  { page: "riders", permission: "riders.read" },
  { page: "payments", permission: "payments.read" },
  { page: "refunds", permission: "refunds.read" },
  { page: "invoices", permission: "invoices.read" },
  { page: "users", permission: "users.read" },
  { page: "compliance", permission: "compliance.read" },
  { page: "audit", permission: "audit.read" },
  { page: "recipients", permission: "recipients.read" },
  { page: "vehicles", permission: "vehicles.read" },
  { page: "dashboard", permission: "dashboard.read" },
  { page: "manifests", permission: "manifests.read" },
  { page: "statements", permission: "statements.read" },
  { page: "claims", permission: "claims.read" },
  { page: "contracts", permission: "contracts.read" },
  { page: "settings", permission: "settings.read" },
  { page: "notifications", permission: "notifications.read" },
] as const satisfies readonly { page: PageId; permission: string }[];

export type MenuPermission = (typeof menuEntries)[number]["permission"];
