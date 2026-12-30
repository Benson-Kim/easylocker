import { OrganisationPage } from "../../../features/portal/OrganisationPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.organisation");

export default function Page() {
  return <OrganisationPage />;
}
