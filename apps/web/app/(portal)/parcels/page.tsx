import { ParcelsPage } from "../../../features/portal/ParcelsPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.parcels");

export default function Page() {
  return <ParcelsPage />;
}
