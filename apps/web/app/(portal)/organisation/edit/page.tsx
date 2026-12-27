import { EditOrganisationPage } from "../../../../features/portal/EditOrganisationPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.organisation");

export default function Page() {
  return <EditOrganisationPage />;
}
