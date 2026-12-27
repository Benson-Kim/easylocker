import { OnePersonPage } from "../../../../features/portal/PeoplePages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.users");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <OnePersonPage shownId={(await params).id} />;
}
