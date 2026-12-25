import { TillPage } from "../../../../features/portal/TillPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("till.title");

export default function Page() {
  return <TillPage />;
}
