import { PayOnDeliveryPage } from "../../../features/portal/PayOnDeliveryPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.payOnDelivery");

export default function Page() {
  return <PayOnDeliveryPage />;
}
