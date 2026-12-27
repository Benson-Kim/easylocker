import { OneSettingPage } from "../../../../features/portal/SettingPages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.settings");

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ name: string }>;
  searchParams: Promise<{ place?: unknown }>;
}) {
  return <OneSettingPage name={(await params).name} place={(await searchParams).place} />;
}
