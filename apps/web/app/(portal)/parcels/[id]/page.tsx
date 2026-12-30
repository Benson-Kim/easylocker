import { ParcelPage } from "../../../../features/portal/ParcelPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";
import { areRecipientPagesOpen } from "../../../../lib/recipientAccess";

export const generateMetadata = () => pageTitle("parcel.title");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ParcelPage parcelId={id} hasBuyerPages={areRecipientPagesOpen(process.env)} />;
}
