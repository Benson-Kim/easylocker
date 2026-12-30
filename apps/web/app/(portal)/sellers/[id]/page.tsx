import { OneSellerPage } from "../../../../features/portal/SellerPages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.sellers");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <OneSellerPage sellerId={(await params).id} />;
}
