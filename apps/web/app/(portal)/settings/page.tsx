import { SettingsPage } from "../../../features/portal/SettingPages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.settings");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ place?: unknown }>;
}) {
  return <SettingsPage place={(await searchParams).place} />;
}
