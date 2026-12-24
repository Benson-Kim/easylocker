import { SignInPage } from "../../features/portal/SignInPage";
import { pageTitle } from "../../lib/i18n/pageTitle";
import { returnPath } from "../../lib/navigation/returnPath";

export const generateMetadata = () => pageTitle("signIn.title");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return <SignInPage next={returnPath((await searchParams).next)} />;
}
