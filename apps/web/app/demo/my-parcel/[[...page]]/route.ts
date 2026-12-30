import { respondWithSample } from "../../../../features/demo/recipient/respond";
import { pageAt } from "../../../../features/recipient/address";
import { isDemoEnabled } from "../../../../lib/demoAccess";
import { notThere } from "../../../../lib/notThere";

async function answer(
  request: Request,
  { params }: { params: Promise<{ page?: string[] }> },
): Promise<Response> {
  const page = pageAt((await params).page ?? []);
  if (page === null || !isDemoEnabled(process.env)) return notThere();
  return respondWithSample(request, page);
}

export const dynamic = "force-dynamic";
export { answer as GET, answer as POST };
