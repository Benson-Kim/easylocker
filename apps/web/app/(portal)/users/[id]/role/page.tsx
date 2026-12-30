import { PersonRolePage } from "../../../../../features/portal/PeoplePages";
import { pageTitle } from "../../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.users");

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ instead?: unknown }>;
}) {
  return <PersonRolePage shownId={(await params).id} instead={(await searchParams).instead} />;
}
