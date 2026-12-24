import {
  AuditOutlined,
  BankOutlined,
  BellOutlined,
  CarOutlined,
  ContactsOutlined,
  CustomerServiceOutlined,
  DashboardOutlined,
  EnvironmentOutlined,
  ExclamationCircleOutlined,
  FileTextOutlined,
  InboxOutlined,
  PlusCircleOutlined,
  ProfileOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  TeamOutlined,
  TransactionOutlined,
  WalletOutlined,
} from "@ant-design/icons";
import type { ComponentType } from "react";

import type { MessageKey } from "../i18n/translate";

export interface NavigationPage {
  label: MessageKey;
  path: string;
  Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
}

export const pages = {
  problems: { label: "nav.problems", path: "/problems", Icon: ExclamationCircleOutlined },
  manifests: { label: "nav.manifests", path: "/manifests", Icon: ProfileOutlined },
  cases: { label: "nav.cases", path: "/cases", Icon: CustomerServiceOutlined },
  parcels: { label: "nav.parcels", path: "/parcels", Icon: InboxOutlined },
  places: { label: "nav.places", path: "/places", Icon: EnvironmentOutlined },
  book: { label: "nav.book", path: "/book", Icon: PlusCircleOutlined },
  money: { label: "nav.money", path: "/money", Icon: WalletOutlined },
  riders: { label: "nav.riders", path: "/riders", Icon: TeamOutlined },
  payments: { label: "nav.payments", path: "/payments", Icon: WalletOutlined },
  refunds: { label: "nav.refunds", path: "/refunds", Icon: TransactionOutlined },
  invoices: { label: "nav.invoices", path: "/invoices", Icon: FileTextOutlined },
  users: { label: "nav.users", path: "/users", Icon: TeamOutlined },
  compliance: { label: "nav.compliance", path: "/compliance", Icon: SafetyCertificateOutlined },
  audit: { label: "nav.audit", path: "/audit", Icon: AuditOutlined },
  recipients: { label: "nav.recipients", path: "/recipients", Icon: ContactsOutlined },
  vehicles: { label: "nav.vehicles", path: "/vehicles", Icon: CarOutlined },
  dashboard: { label: "nav.dashboard", path: "/dashboard", Icon: DashboardOutlined },
  statements: { label: "nav.statements", path: "/statements", Icon: BankOutlined },
  claims: { label: "nav.claims", path: "/claims", Icon: SafetyCertificateOutlined },
  contracts: { label: "nav.contracts", path: "/contracts", Icon: AuditOutlined },
  settings: { label: "nav.settings", path: "/settings", Icon: SettingOutlined },
  notifications: { label: "nav.notifications", path: "/notifications", Icon: BellOutlined },
} as const satisfies Record<string, NavigationPage>;

export type PageId = keyof typeof pages;

/**
 * The one map from menu entry to permission, in menu order. Manifests appears twice because
 * dispatchers work from it and operations only look things up in it; the first match wins.
 */
export const menuEntries = [
  { page: "problems", permission: "custody_exceptions.read" },
  { page: "manifests", permission: "manifests.dispatch" },
  { page: "cases", permission: "cases.read" },
  { page: "parcels", permission: "parcels.read" },
  { page: "places", permission: "locations.read" },
  { page: "book", permission: "parcels.book" },
  { page: "money", permission: "seller_money.read" },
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
