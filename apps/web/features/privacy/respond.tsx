import { NONCE_HEADER } from "../../lib/security/headers";
import { changedLanguage, visitLanguage } from "../recipient/respond";
import { NoticePage } from "./NoticePage";

export async function showNotice(request: Request): Promise<Response> {
  const elsewhere = changedLanguage(request);
  if (elsewhere) return elsewhere;
  const { renderToStaticMarkup } = await import("react-dom/server");
  const markup = renderToStaticMarkup(
    <NoticePage
      language={visitLanguage(request)}
      nonce={request.headers.get(NONCE_HEADER) ?? ""}
    />,
  );
  return new Response(`<!doctype html>${markup}`, {
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "private, no-store",
      "X-Robots-Tag": "noindex, nofollow, noarchive",
      Vary: "Cookie",
    },
  });
}
