import { AddPlacePage } from "../../../../features/portal/PlacePages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.places");

export default function Page() {
  return <AddPlacePage />;
}
