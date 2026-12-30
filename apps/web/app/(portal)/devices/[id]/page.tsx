import { OneDevicePage } from "../../../../features/portal/DevicePages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.devices");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <OneDevicePage deviceId={(await params).id} />;
}
