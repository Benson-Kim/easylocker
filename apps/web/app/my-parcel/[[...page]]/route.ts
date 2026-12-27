import { privacyHref } from "../../../features/privacy/open";
import { addressOf, pageAt, RECIPIENT_PATH } from "../../../features/recipient/address";
import { notBuiltPort } from "../../../features/recipient/notBuilt";
import { respond } from "../../../features/recipient/respond";
import { systemClock } from "../../../lib/clock/system";
import { notThere } from "../../../lib/notThere";
import { areRecipientPagesOpen } from "../../../lib/recipientAccess";

async function answer(
  request: Request,
  { params }: { params: Promise<{ page?: string[] }> },
): Promise<Response> {
  const page = pageAt((await params).page ?? []);
  if (page === null || !areRecipientPagesOpen(process.env)) return notThere();
  return respond(request, page, {
    port: notBuiltPort,
    now: systemClock(),
    privacyHref: privacyHref(process.env),
    href: (to, step) => addressOf(RECIPIENT_PATH, to, step),
    newKey: () => crypto.randomUUID(),
  });
}

export const dynamic = "force-dynamic";
export { answer as GET, answer as POST };
