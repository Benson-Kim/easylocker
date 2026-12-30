import { definePage, type Shown } from "../page";
import { AsOf, Ask, Box, Carried, LastDigits, Press, Row, Tag } from "../parts";
import type { Glimpse } from "../port";
import { statusTag } from "../statusTag";
import { type PageId, PRESSED, typed, type View } from "../view";
import { prove } from "./find";

function digits(view: View, action: "show" | "goOn") {
  const { words, attempt } = view;
  const problem = attempt?.problem;
  const pressed = Object.fromEntries(
    Object.entries(attempt?.values ?? {}).filter(([name]) => name !== "digits"),
  );
  return (
    <Ask view={view}>
      {typed(view, PRESSED) ? <Carried values={pressed} /> : null}
      <LastDigits
        view={view}
        label={words.t("other.digits")}
        problem={
          problem?.kind === "noMatch" ? words.count("other.noMatch", problem.triesLeft) : null
        }
      />
      <Press action={action} look="main">
        {words.t(action === "show" ? "other.show" : "check.go")}
      </Press>
    </Ask>
  );
}

/** What anyone sees who holds the link and has not shown whose parcel it is. */
export const otherPhonePage = definePage<Glimpse>({
  id: "parcel",
  needs: "link",
  load: (port) => port.glimpse(),
  offline: (_, { words }) => words.runs("other.offline"),
  acts: { show: (asked) => prove(asked, "parcel") },
  show: ({ progress, asOf }, view) => {
    const { t } = view.words;
    const hasEnded = progress === "ended";
    return {
      title: t(`other.${progress}`),
      back: null,
      body: (
        <>
          {hasEnded ? null : (
            <Row>
              <Tag {...statusTag(progress === "moving" ? "IN_TRANSIT" : "AT_POINT")}>
                {t(progress === "moving" ? "status.IN_TRANSIT" : "status.AT_POINT")}
              </Tag>
              <AsOf at={asOf} view={view} />
            </Row>
          )}
          <p>{t(hasEnded ? "other.endedBody" : "other.hidden")}</p>
          <Box title={t(hasEnded ? "other.wasYours" : "other.isYours")}>{digits(view, "show")}</Box>
          {hasEnded ? null : <p>{t("other.notYours")}</p>}
        </>
      ),
    };
  },
});

const READ_ONLY: readonly PageId[] = ["payment", "myReport"];

/** Asked once, before the first change from a phone that only opened the link. */
export const checkPage = (page: PageId) =>
  definePage<null>({
    id: page,
    needs: "reader",
    load: () => Promise.resolve(null),
    offline: (_, { words }) => words.runs("other.offline"),
    acts: { goOn: (asked) => prove(asked, page) },
    show: (_, view): Shown => {
      const { t } = view.words;
      return {
        title: t("check.title"),
        body: (
          <>
            <p>{t(READ_ONLY.includes(page) ? "check.read" : "check.change")}</p>
            {digits(view, "goOn")}
            <p>{t("check.never")}</p>
          </>
        ),
      };
    },
  });
