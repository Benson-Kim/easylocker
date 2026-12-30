import { FindPage } from "../../../features/portal/FindPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.find");

export default function Page() {
  return <FindPage />;
}
