import { PlacesPage } from "../../../features/portal/PlacePages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.places");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, unknown>>;
}) {
  return <PlacesPage query={await searchParams} />;
}
