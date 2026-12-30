import { RecipientPage } from "../../../../features/portal/RecipientPage";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.recipients");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <RecipientPage recipientId={id === "new" ? null : id} />;
}
