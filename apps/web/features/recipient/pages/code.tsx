import type { ReactNode } from "react";

import { definePage, type Shown } from "../page";
import {
  Actions,
  Ask,
  Box,
  CallUs,
  Done,
  Go,
  Mark,
  Note,
  Press,
  Reference,
  Rich,
  TextLink,
} from "../parts";
import type { CodeState } from "../port";
import type { View } from "../view";
import { senderNames } from "../words";

function Dial({ view, children }: { view: View; children?: ReactNode }) {
  const { t, runs } = view.words;
  return (
    <Box title={t("code.now")}>
      <p>{children ?? <Rich runs={runs("code.now.dial")} />}</p>
    </Box>
  );
}

function sentPage(
  { at, isNew, isForShop, arrival }: Extract<CodeState, { kind: "sent" }>,
  view: View,
): Shown {
  const { words, href, step } = view;
  const { t, runs } = words;
  const names = senderNames(words, "or");
  const time = words.recent(at, view.now);
  if (step.step === "not-come") {
    return {
      title: t("code.notCome.title"),
      body: (
        <>
          <p>{t(`code.notCome.${arrival}`, { time })}</p>
          <Dial view={view}>
            <Rich runs={runs("code.now.noData")} />
          </Dial>
          <Ask view={view}>
            <Actions>
              <CallUs words={words} />
              <Press action="send" icon="message">
                {t("code.once")}
              </Press>
            </Actions>
          </Ask>
        </>
      ),
    };
  }
  if (arrival === "failed") {
    return {
      title: t("code.failed"),
      mark: <Mark icon="failed" tone="failed" />,
      body: (
        <>
          <p>{t("code.failed.body", { time })}</p>
          <Ask view={view}>
            <Actions>
              <Press action="send" look="main" icon="again">
                {t("code.once")}
              </Press>
              <CallUs words={words} look="plain" />
            </Actions>
          </Ask>
        </>
      ),
    };
  }
  return {
    title: t(isNew ? "code.sentNew" : "code.sent", { time }),
    mark: <Done />,
    body: (
      <>
        {isNew ? (
          <Note tone="attention" icon="swap" title={t("code.old")}>
            <p>{t("code.old.body")}</p>
          </Note>
        ) : null}
        <p>{names ? <Rich runs={runs("code.look", { names })} /> : t("code.look.anyName")}</p>
        <Box title={t("code.who")}>
          <p>{t("code.who.body")}</p>
          <p>{t("code.meaning")}</p>
        </Box>
        <Go to={href(isForShop ? "collect" : "rider")} look="main">
          {t(isForShop ? "parcel.howToCollect" : "parcel.out.see")}
        </Go>
        <TextLink to={href("code", { step: "not-come" })}>{t("code.notCome")}</TextLink>
      </>
    ),
  };
}

export const codePage = definePage<CodeState>({
  id: "code",
  needs: "reader",
  load: (port) => port.code(),
  offline: (_, { words }) => words.runs("code.offline"),
  readerActs: ["send"],
  acts: {
    send: async ({ port, key }) => {
      await port.sendCode(key);
      return { go: "code" };
    },
  },
  show: (code, view) => {
    const { words, href, now } = view;
    const { t, runs } = words;
    switch (code.kind) {
      case "ready":
        return {
          title: t("code.title"),
          body: (
            <>
              <p>{t("code.intro")}</p>
              <Ask view={view}>
                <Press action="send" look="main" icon="message">
                  {t("code.send")}
                </Press>
              </Ask>
              <Note tone="neutral" icon="shield" title={t("code.never")}>
                <p>{t("code.never.body")}</p>
              </Note>
              <p>
                <Rich runs={runs("code.notWithYou")} />
              </p>
            </>
          ),
        };
      case "sent":
        return sentPage(code, view);
      case "tooOften":
        return {
          title: t("code.often", { time: words.recent(code.againAt, now) }),
          body: (
            <>
              <p>
                {words.count(
                  code.per === "hour" ? "code.often.body" : "code.often.day",
                  code.times,
                )}
              </p>
              <Dial view={view} />
              <CallUs words={words} />
            </>
          ),
        };
      case "locked":
        return {
          title: t("code.locked"),
          mark: <Mark icon="lock" tone="neutral" />,
          body: (
            <>
              <p>{t("code.locked.body")}</p>
              <p>{t("code.locked.call")}</p>
              <CallUs words={words} />
            </>
          ),
        };
      case "notYet":
        return {
          title: t("code.notYet"),
          body: (
            <>
              <p>{t("code.notYet.body")}</p>
              <p>{t("code.notYet.warning")}</p>
              <Go to={href("parcel")} look="main">
                {t("code.notYet.see")}
              </Go>
            </>
          ),
        };
      case "cannotSend":
        return {
          title: t("code.cannot"),
          body: (
            <>
              <p>{t("code.cannot.body")}</p>
              <Box title={t("code.cannot.other")}>
                <p>
                  <Rich runs={runs("code.cannot.dial")} />
                </p>
              </Box>
              <Ask view={view}>
                <Actions>
                  <CallUs words={words} />
                  <Press action="send" icon="again">
                    {t("code.cannot.again")}
                  </Press>
                </Actions>
              </Ask>
              <Reference code={code.reference} at={code.at} words={words} />
            </>
          ),
        };
    }
  },
});
