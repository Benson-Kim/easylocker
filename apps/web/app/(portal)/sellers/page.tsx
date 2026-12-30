import { SellersPage } from "../../../features/portal/SellerPages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.sellers");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, unknown>>;
}) {
  return <SellersPage show={(await searchParams).show} />;
}
