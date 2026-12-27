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
  team: { label: "nav.team", path: "/team" },
  account: { label: "nav.account", path: "/account" },
} as const satisfies Record<string, NavigationPage>;

export type PageId = keyof typeof pages;

/** Where the seller's own till is set. It belongs to the page of the organisation. */
export const TILL_PATH = `${pages.organisation.path}/till`;
export const EDIT_ORGANISATION_PATH = `${pages.organisation.path}/edit`;
export const PAY_FEE_PATH = `${pages.money.path}/pay`;
export const STATEMENTS_PATH = `${pages.money.path}/statements`;
export const PASSWORD_PATH = `${pages.account.path}/password`;

/**
 * Pages the server cannot fill yet. Outside the demo they have no menu entry and no address,
 * because a page about money that leads nowhere is worse than none.
 */
export const closedPages: readonly PageId[] = ["money"];

/**
 * The one map from menu entry to permission, in menu order. Only sellers may book, so booking also
 * opens the pages that are about booking. Manifests appears twice because
 * dispatchers work from it and operations only look things up in it; the first match wins.
 * `also` is a second permission the page needs: our own staff may change organisations too, and
 * that page is about a seller's own. `unless` keeps out whoever has a page of their own for it.
 * An entry without a permission is for everyone who is signed in.
 */
export const menuEntries = [
  { page: "home", permission: "parcels.book" },
  { page: "problems", permission: "custody_exceptions.read" },
  { page: "manifests", permission: "manifests.dispatch" },
  { page: "cases", permission: "cases.read" },
  { page: "parcels", permission: "parcels.read" },
  { page: "places", permission: "locations.read" },
  { page: "book", permission: "parcels.book" },
  { page: "payOnDelivery", permission: "pay_on_delivery.answer" },
  { page: "money", permission: "seller_money.read" },
  { page: "drafts", permission: "parcels.book" },
  { page: "returns", permission: "parcels.return" },
  { page: "riders", permission: "riders.read" },
  { page: "payments", permission: "payments.read" },
  { page: "refunds", permission: "refunds.read" },
  { page: "invoices", permission: "invoices.read" },
  { page: "users", permission: "users.read", unless: "parcels.book" },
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
  { page: "organisation", permission: "organisations.update", also: "parcels.book" },
  { page: "team", permission: "users.read", also: "parcels.book" },
  { page: "account", permission: null },
] as const satisfies readonly {
  page: PageId;
  permission: string | null;
  also?: string;
  unless?: string;
}[];

export type MenuPermission = NonNullable<(typeof menuEntries)[number]["permission"]>;
