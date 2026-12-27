import { isAwayPageWanted } from "../../features/away/wanted";
import { workerScript } from "../../features/away/worker";

export function GET(): Response {
  return new Response(workerScript(isAwayPageWanted(process.env)), {
    headers: { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-cache" },
  });
}

export const dynamic = "force-dynamic";
