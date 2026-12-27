import { isIP } from "node:net";

/** Each proxy adds the address it saw at the end, so only the last entries can be believed. */
export function clientAddress(request: Request, trustedProxies: number): string | null {
  if (trustedProxies === 0) return null;
  const chain = (request.headers.get("x-forwarded-for") ?? "").split(",");
  const address = chain.at(-trustedProxies)?.trim() ?? "";
  return isIP(address) ? address : null;
}
