import { DashboardPage } from "../../../features/portal/DashboardPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.dashboard");

export default function Page() {
  return <DashboardPage />;
}
