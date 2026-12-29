import { ParcelsPage } from "../../../features/portal/ParcelsPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";
import { parcelViewFrom } from "../../../lib/navigation/parcelViews";

export const generateMetadata = () => pageTitle("nav.parcels");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return <ParcelsPage view={parcelViewFrom((await searchParams).show)} />;
}
