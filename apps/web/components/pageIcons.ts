import {
  AuditOutlined,
  BankOutlined,
  BellOutlined,
  CarOutlined,
  CloudUploadOutlined,
  ContactsOutlined,
  CustomerServiceOutlined,
  DashboardOutlined,
  EnvironmentOutlined,
  ExclamationCircleOutlined,
  FileTextOutlined,
  HomeOutlined,
  InboxOutlined,
  PlusCircleOutlined,
  ProfileOutlined,
  RollbackOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  TeamOutlined,
  TransactionOutlined,
  WalletOutlined,
} from "@ant-design/icons";
import type { ComponentType } from "react";

import type { PageId } from "../lib/navigation/entries";

/** Apart from the list of pages, because a server page may read that and icons only load in clients. */
export const pageIcons: Record<
  PageId,
  ComponentType<{ className?: string; "aria-hidden"?: boolean }>
> = {
  home: HomeOutlined,
  returns: RollbackOutlined,
  drafts: CloudUploadOutlined,
  problems: ExclamationCircleOutlined,
  manifests: ProfileOutlined,
  cases: CustomerServiceOutlined,
  parcels: InboxOutlined,
  places: EnvironmentOutlined,
  book: PlusCircleOutlined,
  money: WalletOutlined,
  riders: TeamOutlined,
  payments: WalletOutlined,
  refunds: TransactionOutlined,
  invoices: FileTextOutlined,
  users: TeamOutlined,
  compliance: SafetyCertificateOutlined,
  audit: AuditOutlined,
  recipients: ContactsOutlined,
  vehicles: CarOutlined,
  dashboard: DashboardOutlined,
  statements: BankOutlined,
  claims: SafetyCertificateOutlined,
  contracts: AuditOutlined,
  settings: SettingOutlined,
  notifications: BellOutlined,
};
