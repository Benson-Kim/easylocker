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
  payOnDelivery: { label: "nav.payOnDelivery", path: "/pay-on-delivery" },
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
  organisation: { label: "nav.organisation", path: "/organisation" },
  approvals: { label: "nav.approvals", path: "/approvals" },
  sellers: { label: "nav.sellers", path: "/sellers" },
  devices: { label: "nav.devices", path: "/devices" },
} as const satisfies Record<string, NavigationPage>;

export type PageId = keyof typeof pages;

/** Where the seller's own till is set. It belongs to the page of the organisation. */
export const TILL_PATH = `${pages.organisation.path}/till`;

/** What our staff wrote down as somebody's own, for whoever is signed in. */
export const WITH_ME_PATH = "/with-me";

/** Where our own staff look for a parcel. What they type never goes into the address. */
export const FIND_PATH = "/find";

/**
 * Pages the server cannot fill yet. Outside the demo they have no menu entry, because a page that
 * leads nowhere is worse than none.
 */
export const closedPages: readonly PageId[] = [
  "cases",
  "payments",
  "refunds",
  "invoices",
  "compliance",
  "audit",
  "statements",
  "claims",
  "contracts",
  "notifications",
];

/**
 * The one map from menu entry to permission, in menu order. Only sellers may book, so booking also
 * opens the pages that are about booking. Manifests appears twice because
 * dispatchers work from it and operations only look things up in it; the first match wins.
 * `also` is a second permission the page needs: our own staff may change organisations and send
 * parcels back too, and those pages are about a seller's own. `unless` keeps out whoever has a page of their own for it.
 * Our own staff are the only ones who hold `approvals.decide`.
 */
export const menuEntries = [
  { page: "home", permission: "parcels.book" },
  { page: "problems", permission: "custody_exceptions.read" },
  { page: "manifests", permission: "manifests.dispatch" },
  { page: "cases", permission: "cases.read" },
  { page: "parcels", permission: "parcels.read" },
  { page: "places", permission: "locations.read" },
  { page: "approvals", permission: "approvals.decide" },
  { page: "approvals", permission: "settings.manage" },
  { page: "sellers", permission: "organisations.review" },
  { page: "devices", permission: "devices.read", also: "approvals.decide" },
  { page: "book", permission: "parcels.book" },
  { page: "payOnDelivery", permission: "pay_on_delivery.answer" },
  { page: "money", permission: "seller_money.read" },
  { page: "drafts", permission: "parcels.book" },
  { page: "returns", permission: "parcels.return", also: "parcels.book" },
  { page: "riders", permission: "riders.read", unless: "approvals.decide" },
  { page: "payments", permission: "payments.read" },
  { page: "refunds", permission: "refunds.read" },
  { page: "invoices", permission: "invoices.read" },
  { page: "users", permission: "staff.approve" },
  { page: "compliance", permission: "compliance.read" },
  { page: "audit", permission: "audit.read" },
  { page: "recipients", permission: "recipients.read" },
  { page: "vehicles", permission: "vehicles.read" },
  { page: "dashboard", permission: "dashboard.read" },
  { page: "dashboard", permission: "staff.approve" },
  { page: "manifests", permission: "manifests.read", unless: "approvals.decide" },
  { page: "statements", permission: "statements.read" },
  { page: "claims", permission: "claims.read" },
  { page: "contracts", permission: "contracts.read" },
  { page: "settings", permission: "settings.read" },
  { page: "notifications", permission: "notifications.read" },
  { page: "organisation", permission: "organisations.update", also: "parcels.book" },
] as const satisfies readonly {
  page: PageId;
  permission: string;
  also?: string;
  unless?: string;
}[];

export type MenuPermission = (typeof menuEntries)[number]["permission"];
