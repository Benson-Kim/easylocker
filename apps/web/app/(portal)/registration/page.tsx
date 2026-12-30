import { RegistrationPage } from "../../../features/portal/RegistrationPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("register.status.title");

export default function Page() {
  return <RegistrationPage />;
}
