import { DraftsPage } from "../../../features/portal/DraftsPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.drafts");

export default function Page() {
  return <DraftsPage />;
}
