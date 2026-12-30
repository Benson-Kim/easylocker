import type { ReactNode } from "react";

import { otherLanguage } from "../../lib/i18n/translate";
import { color } from "../../theme/tokens";
import { enhance } from "./enhance";
import type { Shown } from "./page";
import { Icon, Rich, TextLink, Title } from "./parts";
import { shrink } from "./shrink";
import { styles } from "./styles";
import type { PageId, View } from "./view";
import { type Run, unbroken } from "./words";

interface DocumentProps {
  page: PageId;
  shown: Shown;
  view: View;
  offline: readonly Run[];
  nonce: string;
  languageHref: string;
}

function Top({ view: { words }, languageHref }: Pick<DocumentProps, "view" | "languageHref">) {
  const { t, language, appName } = words;
  return (
    <header className="top">
      <div className="wide">
        <span className="name">{appName}</span>
        <a href={languageHref} lang={otherLanguage(language)} hrefLang={otherLanguage(language)}>
          {t("shell.other")}
        </a>
      </div>
    </header>
  );
}

function OfflineBar({ view, offline }: Pick<DocumentProps, "view" | "offline">) {
  const { t } = view.words;
  return (
    <div
      className="bar attention"
      role="status"
      tabIndex={-1}
      data-offline=""
      data-always={view.isOffline ? "" : undefined}
      hidden={!view.isOffline}
    >
      <div className="wide">
        <Icon name="offline" />
        <div>
          <p>
            <b>{t("offline.title")}</b>
          </p>
          <p>
            <Rich runs={offline} />
          </p>
        </div>
      </div>
    </div>
  );
}

function Links({ page, view }: Pick<DocumentProps, "page" | "view">) {
  const { words, href, privacyHref } = view;
  const links = [
    ["realSms", "shell.realSms"],
    ["messages", "shell.messages"],
    ["find", "shell.find"],
  ] as const;
  return (
    <nav className="links" aria-label={words.t("parcel.else")}>
      {links
        .filter(([to]) => to !== page)
        .map(([to, label]) => (
          <TextLink key={to} to={href(to)}>
            {words.t(label)}
          </TextLink>
        ))}
      {privacyHref ? <TextLink to={privacyHref}>{words.t("shell.privacy")}</TextLink> : null}
    </nav>
  );
}

function CallLine({ view: { words } }: Pick<DocumentProps, "view">) {
  const { t, hour } = words;
  const { call } = words.contact;
  if (!call) return null;
  return (
    <footer className="foot">
      <div className="wide">
        <a href={`tel:${call.dial}`}>
          <Icon name="phone" />
          <span>
            <b>{t("shell.callWith", { phone: unbroken(call.phone) })}</b>
            <br />
            <span className="quiet">
              {t("shell.hours", { opens: hour(call.opens), closes: hour(call.closes) })}
            </span>
          </span>
        </a>
      </div>
    </footer>
  );
}

function backOf({ back }: Shown, { href }: View): Shown["back"] {
  return back === undefined ? { to: href("parcel"), label: "shell.back" } : back;
}

/** A whole page: what it needs is written in it, and nothing else is fetched. */
export function Document(props: DocumentProps): ReactNode {
  const { shown, view, nonce } = props;
  const { words, attempt } = view;
  const { t, language, appName } = words;
  const back = backOf(shown, view);
  const title = attempt?.problem ? t("shell.problem", { title: shown.title }) : shown.title;
  return (
    <html lang={language}>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="robots" content="noindex, nofollow" />
        <meta name="format-detection" content="telephone=no" />
        <meta name="theme-color" content={color.ink} />
        <link rel="icon" href="data:," />
        <title>{`${title} · ${appName}`}</title>
        <style nonce={nonce}>{styles}</style>
      </head>
      <body>
        <Top {...props} />
        <OfflineBar {...props} />
        <main className="wide">
          {back ? (
            <div className="back">
              <TextLink to={back.to} icon="back">
                {t(back.label)}
              </TextLink>
            </div>
          ) : null}
          {shown.news}
          {shown.mark}
          <Title isNews={shown.mark !== undefined}>{shown.title}</Title>
          {shown.body}
          <Links {...props} />
        </main>
        <CallLine {...props} />
        <p className="busy" role="status" data-busy={t("shell.busy")} />
        {shown.takesPhotos ? <script nonce={nonce}>{`(${shrink.toString()})()`}</script> : null}
        <script nonce={nonce}>{`(${enhance.toString()})()`}</script>
      </body>
    </html>
  );
}
