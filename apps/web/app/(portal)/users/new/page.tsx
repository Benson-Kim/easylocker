import { AddPersonPage } from "../../../../features/portal/PeoplePages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.users");

export default function Page() {
  return <AddPersonPage />;
}
