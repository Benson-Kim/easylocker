import { RecipientsPage } from "../../../features/portal/RecipientsPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.recipients");

export default function Page() {
  return <RecipientsPage />;
}
