import { HomePage } from "../../../features/portal/HomePage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.home");

export default function Page() {
  return <HomePage />;
}
