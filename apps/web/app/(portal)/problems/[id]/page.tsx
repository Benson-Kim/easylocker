import { OneProblemPage } from "../../../../features/portal/ProblemPages";
import { pageTitle } from "../../../../lib/i18n/pageTitle";

export const generateMetadata = () => pageTitle("nav.problems");

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <OneProblemPage problemId={(await params).id} />;
}
