import { TeamPage } from "../../../features/portal/TeamPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.team");

export default function Page() {
  return <TeamPage />;
}
