import { notFound } from "next/navigation";

import { OtherPage } from "../../../features/portal/OtherPage";
import { isPageId } from "../../../lib/navigation/menu";

export default async function Page({ params }: { params: Promise<{ page: string }> }) {
  const { page } = await params;
  if (!isPageId(page)) notFound();
  return <OtherPage page={page} />;
}
