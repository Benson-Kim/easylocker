import { privacyHref } from "../../features/privacy/open";
import { showNotice } from "../../features/privacy/respond";
import { notThere } from "../../lib/notThere";

export function GET(request: Request): Response | Promise<Response> {
  return privacyHref(process.env) === null ? notThere() : showNotice(request);
}

export const dynamic = "force-dynamic";
