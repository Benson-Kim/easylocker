import { ParcelPage } from "../../../../features/portal/ParcelPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";
import { recordId } from "../../../../lib/navigation/staffPaths";

export const generateMetadata = () => pageTitle("parcel.title");

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Record<string, unknown>>;
}) {
  const { approval } = await searchParams;
  return <ParcelPage parcelId={(await params).id} approvalId={recordId(approval)} />;
}
