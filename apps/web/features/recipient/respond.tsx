import { LANGUAGE_COOKIE, languageCookie, languageFrom } from "../../lib/i18n/languagePreference";
import { isLanguage, type Language, otherLanguage } from "../../lib/i18n/translate";
import { NONCE_HEADER } from "../../lib/security/headers";
import { stepIn } from "./address";
import { Document } from "./Document";
import { refusedRequest } from "./failures";
import type { Form } from "./page";
import { pages } from "./pages";
import { type Answer, answer, type Posted, type Site, type Visit } from "./serve";
import type { PageId, View } from "./view";
import { wordsIn } from "./words";

const KB = 1024;
const LARGEST_FORM = 16 * KB;
/** The web server cuts anything longer than 10 MB, so more than this is refused whole. */
const LARGEST_FORM_WITH_PHOTOS = 9.5 * KB * KB;
const PAGES_WITH_PHOTOS: readonly PageId[] = ["report", "myReport"];

/** Never kept by a cache, never listed by a search engine. */
const privately = {
  "Cache-Control": "private, no-store",
  "X-Robots-Tag": "noindex, nofollow, noarchive",
  Vary: "Cookie",
};

/** Phones from before 2020, and iPhones before iOS 16.4, say only the origin or the page. */
export function isFromOurPage({ headers }: Request): boolean {
  const site = headers.get("sec-fetch-site");
  if (site !== null) return site === "same-origin";
  const from = headers.get("origin") ?? headers.get("referer");
  return from !== null && URL.canParse(from) && new URL(from).host === (headers.get("host") ?? "");
}

function readForm(data: FormData): Posted {
  const texts = (name: string) =>
    data.getAll(name).filter((value): value is string => typeof value === "string");
  const text = (name: string) => texts(name)[0] ?? "";
  const names = [...new Set(data.keys())].filter((name) => name !== "do" && name !== "key");
  const form: Form = {
    text,
    all: texts,
    files: (name) => data.getAll(name).filter((value): value is File => value instanceof File),
  };
  return {
    action: text("do"),
    key: text("key"),
    form,
    values: Object.fromEntries(
      names.map((name) => [name, texts(name)] as const).filter(([, values]) => values.length > 0),
    ),
  };
}

function cookieIn(request: Request, wanted: string): string | undefined {
  const cookies = (request.headers.get("cookie") ?? "").split(/;\s*/);
  return cookies.find((cookie) => cookie.startsWith(`${wanted}=`))?.slice(wanted.length + 1);
}

const isSecure = (request: Request) =>
  (request.headers.get("x-forwarded-proto") ?? new URL(request.url).protocol).startsWith("https");

function redirect(to: string, request: Request, language: Language | null): Response {
  const headers = new Headers({ ...privately, Location: to });
  if (language) headers.set("Set-Cookie", languageCookie(language, isSecure(request)));
  return new Response(null, { status: 303, headers });
}

function languageHref(request: Request, language: Language): string {
  const query = new URL(request.url).searchParams;
  query.set("language", otherLanguage(language));
  return `?${query}`;
}

export async function drawPage(
  page: PageId,
  { shown, view, offline, status }: Extract<Answer, { kind: "page" }>,
  request: Request,
): Promise<Response> {
  // A static import of the renderer is refused in a route, because pages normally do without it.
  const { renderToStaticMarkup } = await import("react-dom/server");
  const markup = renderToStaticMarkup(
    <Document
      page={page}
      shown={shown}
      view={view}
      offline={offline}
      nonce={request.headers.get(NONCE_HEADER) ?? ""}
      languageHref={languageHref(request, view.words.language)}
    />,
  );
  return new Response(`<!doctype html>${markup}`, {
    status,
    headers: { ...privately, "Content-Type": "text/html; charset=utf-8" },
  });
}

async function postedIn(request: Request, page: PageId): Promise<Posted | "notOurs" | "tooLarge"> {
  if (!isFromOurPage(request)) return "notOurs";
  const size = Number(request.headers.get("content-length") ?? Number.NaN);
  const largest = PAGES_WITH_PHOTOS.includes(page) ? LARGEST_FORM_WITH_PHOTOS : LARGEST_FORM;
  if (!(size <= largest)) return "tooLarge";
  try {
    return readForm(await request.formData());
  } catch {
    return "notOurs";
  }
}

export const visitLanguage = (request: Request): Language =>
  languageFrom(cookieIn(request, LANGUAGE_COOKIE));

/** Sends the browser on to the same page once it asked for the other language. */
export function changedLanguage(request: Request): Response | null {
  const url = new URL(request.url);
  const asked = url.searchParams.get("language");
  if (request.method !== "GET" || !isLanguage(asked)) return null;
  url.searchParams.delete("language");
  return redirect(`${url.pathname}${url.search}`, request, asked);
}

/** Answers one request for one page with a finished page, or sends the browser on. */
export async function respond(request: Request, page: PageId, site: Site): Promise<Response> {
  const elsewhere = changedLanguage(request);
  if (elsewhere) return elsewhere;
  const step = stepIn(new URL(request.url).searchParams);
  const words = wordsIn(visitLanguage(request), site.contact);
  const visit = (posted: Visit["posted"]): Visit => ({ page, step, words, posted });
  if (request.method !== "POST") return finish(await answer(site, visit(null)));

  const posted = await postedIn(request, page);
  if (typeof posted !== "string") return finish(await answer(site, visit(posted)));
  const view: View = {
    words,
    now: site.now,
    href: site.href,
    privacyHref: site.privacyHref ?? null,
    step,
    attempt: null,
    isOffline: false,
    key: "",
  };
  return drawPage(
    page,
    {
      kind: "page",
      status: posted === "tooLarge" ? 413 : 403,
      shown: refusedRequest(posted, pages[page], view),
      view,
      offline: words.runs("other.offline"),
    },
    request,
  );

  function finish(given: Answer): Response | Promise<Response> {
    return given.kind === "go"
      ? redirect((site.onward ?? site.href)(given.page, given.step), request, given.language)
      : drawPage(page, given, request);
  }
}
