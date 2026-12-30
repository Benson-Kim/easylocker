import { ApprovalsPage } from "../../../features/portal/ApprovalPages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.approvals");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, unknown>>;
}) {
  return <ApprovalsPage query={await searchParams} />;
}
