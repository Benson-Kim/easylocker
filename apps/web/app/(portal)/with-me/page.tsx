import { WithMePage } from "../../../features/portal/WithMePage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.home");

export default function Page() {
  return <WithMePage />;
}
