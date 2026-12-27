import { ProblemsPage } from "../../../features/portal/ProblemPages";
import { pageTitle } from "../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.problems");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, unknown>>;
}) {
  return <ProblemsPage query={await searchParams} />;
}
