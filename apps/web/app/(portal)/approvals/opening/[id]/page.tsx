import { OneApprovalPage } from "../../../../../features/portal/ApprovalPages";
import { pageTitle } from "../../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.approvals");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <OneApprovalPage group="places" requestId={(await params).id} />;
}
