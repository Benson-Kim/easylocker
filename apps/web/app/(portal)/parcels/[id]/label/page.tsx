import { LabelPage } from "../../../../../features/portal/LabelPage";
import { pageTitle } from "../../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("label.title");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <LabelPage parcelId={(await params).id} />;
}
