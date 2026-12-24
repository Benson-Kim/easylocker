import { DemoPreview } from "../../../features/demo/DemoPreview";
import type { QueryValues } from "../../../features/demo/selection";

export default async function DemoPreviewPage({
  searchParams,
}: {
  searchParams: Promise<QueryValues>;
}) {
  return <DemoPreview query={await searchParams} />;
}
