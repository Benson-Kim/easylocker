import { createProxy } from "@/lib/bff/proxy";
import { proxySettings } from "@/lib/bff/settings";

const answer = createProxy({
  settings: () => proxySettings(process.env),
  fetch: (input, init) => fetch(input, init),
  newRequestId: () => crypto.randomUUID().replaceAll("-", ""),
  log: (entry) => console.info(JSON.stringify(entry)),
});

export const dynamic = "force-dynamic";
export { answer as GET, answer as PATCH, answer as POST, answer as PUT };
