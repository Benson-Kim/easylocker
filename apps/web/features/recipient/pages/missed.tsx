import type { ReactNode } from "react";

import { formatReference } from "../../../lib/format/reference";
import { type Act, definePage, type Shown } from "../page";
import { Actions, Ask, Box, CallUs, Done, Facts, Go, Note, Press, Rich, TextLink } from "../parts";
import type { MissedAnswer, MissedVisit } from "../port";
import type { View } from "../view";

type Choosing = Extract<MissedVisit, { kind: "choosing" }>;

const answering =
  (answer: MissedAnswer): Act =>
  async ({ port, key }) => {
    await port.answerMissed(answer, key);
    return { go: "missed" };
  };

/** Nobody is said to have ignored a call unless a call is on record. */
function Why({ visit, view }: { visit: Choosing; view: View }) {
  const { words, now } = view;
  const { t, count } = words;
  const { reason, riderName: rider, at, until, waitedMinutes, calls, address, isCounted } = visit;
  const time = words.recent(at, now);
  const note = (title: string, body: ReactNode) => (
    <Note tone="attention" icon="warning" title={title}>
      {body}
    </Note>
  );
  switch (reason) {
    case "NO_ANSWER":
      if (calls === null) {
        return note(
          t("missed.noRecord"),
          <p>
            {t("missed.noRecord.body")} {isCounted ? null : t("missed.notCounted")}
          </p>,
        );
      }
      return note(
        t("missed.called"),
        <p>
          {waitedMinutes === null
            ? t("missed.called.short", { rider, time, calls: count("times", calls) })
            : t("missed.called.body", {
                rider,
                time,
                waited: count("minutes", waitedMinutes),
                calls: count("times", calls),
              })}
        </p>,
      );
    case "NOT_FOUND":
      return note(
        t("missed.notFound", { rider }),
        until === null ? null : (
          <p>
            {t("missed.notFound.body", {
              rider,
              near: address.near,
              from: time,
              until: words.recent(until, now),
            })}
          </p>
        ),
      );
    case "NOT_SAFE":
      return note(t("missed.notSafe"), <p>{t("missed.notSafe.body")}</p>);
    case "SELLER_SILENT":
      return note(t("missed.sellerSilent"), <p>{t("missed.sellerSilent.body")}</p>);
    case "LEFT_EARLY":
      return note(t("missed.leftEarly"), <p>{t("missed.leftEarly.body")}</p>);
    case "PLACE_CLOSED":
      return note(
        t("missed.closed"),
        calls === null ? null : (
          <p>{t("missed.called.short", { rider, time, calls: count("times", calls) })}</p>
        ),
      );
    case "REFUSED":
      return note(
        t("missed.refused"),
        <p>{t("missed.refused.body", { when: words.moment(at) })}</p>,
      );
  }
}

function Choice({ visit, view }: { visit: Choosing; view: View }) {
  const { words, href } = view;
  const { t, count } = words;
  const { reason, triesLeft, tries, nextTryOn, seller, address } = visit;
  const isLast = triesLeft === 1;
  const toShop = (
    <Go to={href("place")} icon="shop" {...(isLast ? { look: "main" as const } : {})}>
      {t("door.toShop")}
    </Go>
  );
  const left = <p>{count("missed.left", triesLeft, { seller })}</p>;
  if (isLast) {
    return (
      <Box title={t("missed.now")}>
        <p>{t("missed.lastTry", { tries })}</p>
        <Actions>
          {toShop}
          <Press action="tryAgain">{t("missed.tryLast")}</Press>
        </Actions>
        <p>{t("missed.lastTry.fails", { seller })}</p>
      </Box>
    );
  }
  if (reason === "NOT_FOUND") {
    return (
      <Box title={t("missed.notFound.help")}>
        <p>
          <Rich runs={words.runs("missed.notFound.have", { near: address.near })} />
        </p>
        <Actions>
          <Go to={href("door", { step: "correct" })} look="main" icon="edit">
            {t("missed.notFound.correct")}
          </Go>
          {toShop}
        </Actions>
        <p>{t("missed.free")}</p>
        {left}
      </Box>
    );
  }
  return (
    <Box title={t("missed.now")}>
      <Actions>
        {reason === "NOT_SAFE" ? (
          <Go to={href("door", { step: "correct" })} look="main">
            {t("missed.notSafe.spot")}
          </Go>
        ) : (
          <Press action="tryAgain" look="main">
            {t("missed.tryOn", { weekday: words.weekday(nextTryOn) })}
          </Press>
        )}
        {toShop}
      </Actions>
      <p>{t("missed.free")}</p>
      {left}
    </Box>
  );
}

function refusedPage(visit: Choosing, view: View): Shown {
  const { t } = view.words;
  return {
    title: t("missed.refused.title"),
    body: (
      <>
        <Why visit={visit} view={view} />
        <Ask view={view}>
          <Actions>
            <Press action="didNotRefuse" look="main">
              {t("missed.refused.didNot")}
            </Press>
            <Press action="wantIt">{t("missed.refused.want")}</Press>
            <Press action="refused">{t("missed.refused.yes")}</Press>
          </Actions>
        </Ask>
        <p>{t("missed.refused.silent", { seller: visit.seller })}</p>
        <p>{t("missed.refused.free")}</p>
      </>
    ),
  };
}

function choosing(visit: Choosing, view: View): Shown {
  const { words, href, now } = view;
  const { t, runs } = words;
  const { reason, denied, calls, at, riderName: rider, nextTryOn } = visit;
  if (reason === "REFUSED") return refusedPage(visit, view);
  if (denied) {
    return {
      title: t("missed.thanks"),
      mark: <Done />,
      body: (
        <>
          <p>
            <Rich
              runs={runs("missed.thanks.body", {
                time: words.recent(denied.at, now),
                number: formatReference(denied.report),
              })}
            />
          </p>
          <Ask view={view}>
            <Choice visit={visit} view={view} />
          </Ask>
          <TextLink to={href("myReport")}>{t("parcel.seeReport")}</TextLink>
        </>
      ),
    };
  }
  const isUnproven = reason === "NO_ANSWER" && calls === null;
  return {
    title: words.isSameDay(at, now)
      ? t("missed.title")
      : t("missed.titleOn", { day: words.day(at) }),
    body: (
      <Ask view={view}>
        <Why visit={visit} view={view} />
        {isUnproven ? (
          <Box title={t("missed.didCome")}>
            <div className="pair">
              <Go to="#now">{t("yes")}</Go>
              <Press action="riderDidNotCome">{t("no")}</Press>
            </div>
          </Box>
        ) : null}
        {reason === "NO_ANSWER" && !isUnproven ? (
          <Press action="riderDidNotCome" look="words">
            {t("missed.deny", { rider })}
          </Press>
        ) : null}
        <div id="now">
          <Choice visit={visit} view={view} />
        </div>
        {visit.triesLeft > 1 ? <p>{t("missed.silent", { day: words.day(nextTryOn) })}</p> : null}
      </Ask>
    ),
  };
}

export const missedPage = definePage<MissedVisit>({
  id: "missed",
  needs: "owner",
  load: (port) => port.missedVisit(),
  offline: (_, { words }) => words.runs("missed.offline"),
  failed: { save: ["failed.save.title", "missed.failed.body"] },
  acts: {
    tryAgain: answering("tryAgain"),
    riderDidNotCome: answering("riderDidNotCome"),
    didNotRefuse: answering("didNotRefuse"),
    wantIt: answering("wantIt"),
    refused: answering("refused"),
  },
  show: (visit, view) => {
    const { words, href, now } = view;
    const { t, count, runs } = words;
    switch (visit.kind) {
      case "choosing":
        return choosing(visit, view);
      case "again": {
        const { on, address, report } = visit;
        if (report !== null) {
          return {
            title: t("missed.denied"),
            mark: <Done />,
            body: (
              <>
                <p>
                  <Rich runs={runs("missed.denied.body", { number: formatReference(report) })} />
                </p>
                <Facts
                  facts={[
                    [t("missed.denied.on"), words.day(on)],
                    [t("parcel.bringTo"), address.near],
                  ]}
                />
                <Go to={href("myReport")}>{t("parcel.seeReport")}</Go>
              </>
            ),
          };
        }
        return {
          title: t("missed.again", { day: words.day(on) }),
          mark: <Done />,
          body: (
            <>
              <Facts
                facts={[
                  [t("parcel.bringTo"), address.near],
                  [t("missed.again.code"), t("missed.again.code.note")],
                ]}
              />
              <p>{t("missed.again.phone")}</p>
              <TextLink to={href("door", { step: "correct" })}>{t("missed.again.change")}</TextLink>
            </>
          ),
        };
      }
      case "goesBack":
        return {
          title: t("missed.goesBack", { seller: visit.seller }),
          body: (
            <>
              <p>{t("missed.goesBack.body", { time: words.recent(visit.saidAt, now) })}</p>
              <p>{t("missed.goesBack.mind", { town: visit.town })}</p>
              <CallUs words={words} look="plain" />
            </>
          ),
        };
      case "noneLeft":
        return {
          title: t("missed.none", { seller: visit.seller }),
          body: (
            <>
              <p>{count("missed.none.body", visit.tries)}</p>
              <p>{t("missed.none.want", { town: visit.town, seller: visit.seller })}</p>
              <CallUs words={words} />
            </>
          ),
        };
    }
  },
});
