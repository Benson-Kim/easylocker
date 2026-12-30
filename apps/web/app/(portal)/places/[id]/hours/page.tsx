import { OnePlacePage } from "../../../../../features/portal/PlacePages";
import { pageTitle } from "../../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.places");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <OnePlacePage view="hours" placeId={(await params).id} />;
}
