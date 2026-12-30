import { UsersPage } from "../../../features/portal/PeoplePages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.users");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, unknown>>;
}) {
  return <UsersPage query={await searchParams} />;
}
