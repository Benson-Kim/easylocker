import { notFound } from "next/navigation";

import { BuyerLinkPage } from "../../../../../features/portal/BuyerLinkPage";
import { pageTitle } from "../../../../../lib/i18n/pageTitle";
import { areRecipientPagesOpen } from "../../../../../lib/recipientAccess";

export const generateMetadata = () => pageTitle("buyerLink.title");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!areRecipientPagesOpen(process.env)) notFound();
  return <BuyerLinkPage parcelId={id} />;
}
