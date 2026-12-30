import { CorrectHolderPage } from "../../../../../features/portal/HolderPages";
import { pageTitle } from "../../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("parcel.title");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <CorrectHolderPage parcelId={(await params).id} />;
}
