import { PasswordPage } from "../../../../features/portal/PasswordPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.account");

export default function Page() {
  return <PasswordPage />;
}
