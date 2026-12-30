import { LANGUAGE_COOKIE } from "../../lib/i18n/languagePreference";
import { type Language, translatorFor } from "../../lib/i18n/translate";
import { color, font, measure, radius, size, space } from "../../theme/tokens";
import { awayWords } from "./words";

/** The worker puts a new one in each time it shows the page. */
export const NONCE_LATER = "{nonce}";

const px = (value: number) => `${value}px`;

const styles = [
  `body{margin:0;background:${color.page};color:${color.text};font:${px(font.body.size)}/${px(font.body.line)} system-ui,sans-serif}`,
  `header{padding:${px(space.sm)} ${px(space.md)};background:${color.ink};color:${color.onDark};font-size:${px(font.lead.size)};font-weight:700}`,
  `main{max-width:${px(measure.cardWidth)};margin:0 auto;padding:${px(space.lg)} ${px(space.md)}}`,
  `h1{margin:0;font-size:${px(font.heading.size)};line-height:${px(font.heading.line)}}`,
  `p{margin:${px(space.sm)} 0 0}`,
  `a{display:block;margin-top:${px(space.lg)};padding:${px(space.sm)};border-radius:${px(radius.control)};background:${color.ink};color:${color.onDark};min-height:${px(size.touch - 2 * space.sm)};text-align:center;font-weight:700;text-decoration:none}`,
  `a:focus-visible{outline:${px(measure.focusRing)} solid ${color.focus};outline-offset:${px(measure.focusOffset)}}`,
  `section+section{margin-top:${px(space.xxl)}}`,
  "[hidden]{display:none}",
].join("");

/** Runs in the page as it stands. Without it both languages are shown. */
function settle(cookie: string): void {
  const chosen = new RegExp(`(?:^|; )${cookie}=(\\w+)`).exec(document.cookie)?.[1];
  const sections = [...document.querySelectorAll("section")];
  const own = sections.find(({ lang }) => lang === chosen);
  if (own) {
    for (const section of sections) section.hidden = section !== own;
    document.documentElement.lang = own.lang;
    document.title = own.querySelector("h1")?.textContent ?? document.title;
  }
  window.addEventListener("online", () => window.location.reload());
}

const inLanguage = ([language, words]: [string, (typeof awayWords)[Language]]) =>
  `<section lang="${language}"><h1>${words.title}</h1><p>${words.body}</p><p>${words.ours}</p>` +
  `<a href="">${words.again}</a></section>`;

/** All of it, so that nothing else has to be reached to show it. It says nothing about anyone. */
export const awayPage =
  `<!doctype html><html lang="en"><head><meta charset="utf-8">` +
  `<meta name="viewport" content="width=device-width, initial-scale=1">` +
  `<meta name="theme-color" content="${color.ink}"><link rel="icon" href="data:,">` +
  `<title>${awayWords.en.title}</title><style nonce="${NONCE_LATER}">${styles}</style></head>` +
  `<body><header>${translatorFor("en").t("app.name")}</header><main>` +
  `${Object.entries(awayWords).map(inLanguage).join("")}</main>` +
  `<script nonce="${NONCE_LATER}">(${settle.toString()})("${LANGUAGE_COOKIE}")</script></body></html>`;
