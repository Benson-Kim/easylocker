import { NoticesPage } from "../../../features/portal/NoticePages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.users");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ show?: unknown }>;
}) {
  return <NoticesPage show={(await searchParams).show} />;
}
