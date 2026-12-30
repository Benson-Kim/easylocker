import { DevicesPage } from "../../../features/portal/DevicePages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.devices");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, unknown>>;
}) {
  return <DevicesPage query={await searchParams} />;
}
