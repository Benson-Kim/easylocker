import { BookPage } from "../../../features/portal/BookPage";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("parcels.book");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { draft, like, to, step } = await searchParams;
  return (
    <BookPage
      draftId={typeof draft === "string" ? draft : null}
      likeParcelId={typeof like === "string" ? like : null}
      isReview={step === "review"}
      recipientId={typeof to === "string" ? to : null}
    />
  );
}
