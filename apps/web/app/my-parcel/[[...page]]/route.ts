import { privacyHref } from "../../../features/privacy/open";
import {
  addressOf,
  linkTokenIn,
  pageAt,
  RECIPIENT_PATH,
} from "../../../features/recipient/address";
import { respond } from "../../../features/recipient/respond";
import { contacts } from "../../../features/recipient/serverContact";
import { serverPort } from "../../../features/recipient/serverPort";
import { proxySettings } from "../../../lib/bff/settings";
import { systemClock } from "../../../lib/clock/system";
import { notThere } from "../../../lib/notThere";
import { areRecipientPagesOpen } from "../../../lib/recipientAccess";

const contactAt = contacts({
  settings: () => proxySettings(process.env),
  fetch: (...asked) => fetch(...asked),
});

async function answer(
  request: Request,
  { params }: { params: Promise<{ page?: string[] }> },
): Promise<Response> {
  const segments = (await params).page ?? [];
  const page = pageAt(segments);
  if (page === null || !areRecipientPagesOpen(process.env)) return notThere();
  const now = systemClock();
  const newKey = () => crypto.randomUUID();
  const { port, cookie } = serverPort({
    request,
    settings: () => proxySettings(process.env),
    fetch: (...asked) => fetch(...asked),
    now,
    newKey,
    linkToken: linkTokenIn(segments),
  });
  const response = await respond(request, page, {
    port,
    now,
    contact: await contactAt(now),
    privacyHref: privacyHref(process.env),
    href: (to, step) => addressOf(RECIPIENT_PATH, to, step),
    newKey,
  });
  const kept = cookie();
  if (kept) response.headers.append("Set-Cookie", kept);
  return response;
}

export const dynamic = "force-dynamic";
export { answer as GET, answer as POST };
