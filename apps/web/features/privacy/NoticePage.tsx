import { type Language, otherLanguage, translatorFor } from "../../lib/i18n/translate";
import { color } from "../../theme/tokens";
import { styles } from "../recipient/styles";
import { noticeWords } from "./words";

/** Light enough for the phone of somebody who only waits for a parcel. It needs no script. */
export function NoticePage({ language, nonce }: { language: Language; nonce: string }) {
  const { title, draft, parts, otherLanguage: other } = noticeWords[language];
  const app = translatorFor(language).t("app.name");
  return (
    <html lang={language}>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="robots" content="noindex, nofollow" />
        <meta name="theme-color" content={color.ink} />
        <link rel="icon" href="data:," />
        <title>{`${title} · ${app}`}</title>
        <style nonce={nonce}>{styles}</style>
      </head>
      <body>
        <header className="top">
          <div className="wide">
            <span className="name">{app}</span>
            <a
              href={`?language=${otherLanguage(language)}`}
              lang={otherLanguage(language)}
              hrefLang={otherLanguage(language)}
            >
              {other}
            </a>
          </div>
        </header>
        <main className="wide">
          <h1>{title}</h1>
          <section className="note attention" aria-labelledby="draft">
            <div className="col near">
              <h2 id="draft">{draft.title}</h2>
              <p>{draft.body}</p>
              <ul>
                {draft.missing.map((one) => (
                  <li key={one}>· {one}</li>
                ))}
              </ul>
            </div>
          </section>
          {parts.map((part) => (
            <section key={part.title} className="col near">
              <h2>{part.title}</h2>
              {part.says.map((sentence) => (
                <p key={sentence}>{sentence}</p>
              ))}
            </section>
          ))}
        </main>
      </body>
    </html>
  );
}
