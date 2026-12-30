import { ParcelPage } from "../../../../features/portal/ParcelPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("parcel.title");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <ParcelPage parcelId={(await params).id} />;
}
