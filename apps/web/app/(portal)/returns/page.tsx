import { ReturnsPage } from "../../../features/portal/ReturnsPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.returns");

export default function Page() {
  return <ReturnsPage />;
}
