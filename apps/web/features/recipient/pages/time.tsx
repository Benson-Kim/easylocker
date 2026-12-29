import { definePage, type Shown } from "../page";
import {
  Actions,
  Ask,
  Box,
  CallUs,
  Carried,
  Done,
  Facts,
  Go,
  Press,
  Rich,
  TextLink,
} from "../parts";
import type { MoreTime } from "../port";
import type { View } from "../view";

const SEEN = "seen";
const GIVEN = "given";

function SomeoneOrCall({ view: { words, href } }: { view: View }) {
  return (
    <Actions>
      <Go to={href("someone")} look="main">
        {words.t("time.someone")}
      </Go>
      <CallUs words={words} look="plain" />
    </Actions>
  );
}

/** After the press. The address alone says nothing, so it counts only when time was given. */
function given(time: MoreTime, view: View): Shown | null {
  const { words, href, step } = view;
  const { t } = words;
  if (step.step !== GIVEN || !("wasGiven" in time) || !time.wasGiven) return null;
  return {
    title: t("time.given", { when: words.moment(time.lastDay) }),
    mark: <Done />,
    body: (
      <>
        <p>{t("time.given.body", { shop: time.shop })}</p>
        <p>{t("smsSame")}</p>
        <Go to={href("collect")} look="main">
          {t("parcel.howToCollect")}
        </Go>
        {time.kind === "offer" ? <TextLink to={href("time")}>{t("time.even")}</TextLink> : null}
      </>
    ),
  };
}

function seeOrCall(title: string, body: string, view: View): Shown {
  const { words, href } = view;
  return {
    title,
    body: (
      <>
        <p>{body}</p>
        <Actions>
          <Go to={href("parcel")}>{words.t("time.see")}</Go>
          <CallUs words={words} look="plain" />
        </Actions>
      </>
    ),
  };
}

export const timePage = definePage<MoreTime>({
  id: "time",
  needs: "owner",
  load: (port) => port.moreTime(),
  offline: (_, { words }) => words.runs("time.offline"),
  failed: { save: ["time.failed.title", "time.failed.body"] },
  acts: {
    ask: async ({ port, form, key }) => {
      const answer = await port.askForTime(form.text(SEEN), key);
      return answer === "given" ? { go: "time", step: { step: GIVEN } } : { go: "time" };
    },
  },
  show: (time, view) => {
    const { words, href } = view;
    const { t, runs, moment } = words;
    const news = given(time, view);
    if (news) return news;
    switch (time.kind) {
      case "offer":
        return {
          title: t("time.title"),
          body: (
            <>
              <Box>
                <Facts
                  facts={[
                    [t("time.now"), moment(time.lastDay)],
                    [t("time.new"), moment(time.newLastDay)],
                    [t("time.cost"), t("free")],
                  ]}
                />
              </Box>
              <Ask view={view}>
                <Carried values={{ [SEEN]: [time.seen] }} />
                <Actions>
                  <Press action="ask" look="main">
                    {t("time.yes", { weekday: words.weekday(time.newLastDay) })}
                  </Press>
                  <Go to={href("parcel")}>{t("time.no")}</Go>
                </Actions>
              </Ask>
              <p>{words.count("time.times", time.timesLeft)}</p>
            </>
          ),
        };
      case "noSpace":
      case "closing":
        return {
          title: t(`time.${time.kind}`),
          body: (
            <>
              <p>
                <Rich
                  runs={runs(`time.${time.kind}.body`, {
                    shop: time.shop,
                    when: moment(time.lastDay),
                  })}
                />
              </p>
              <SomeoneOrCall view={view} />
            </>
          ),
        };
      case "mostGiven":
        return {
          title: t("time.most"),
          body: (
            <>
              <p>
                <Rich
                  runs={runs("time.most.body", {
                    when: moment(time.lastDay),
                    seller: time.seller,
                  })}
                />
              </p>
              <SomeoneOrCall view={view} />
            </>
          ),
        };
      case "passed":
        return {
          title: t("parcel.expired.title"),
          body: (
            <>
              <p>{t("time.passed.body", { when: moment(time.endedAt), shop: time.shop })}</p>
              <CallUs words={words} />
            </>
          ),
        };
      case "paused":
        return {
          title: t("time.paused"),
          body: (
            <>
              <p>
                <Rich
                  runs={runs("time.paused.body", {
                    shop: time.shop,
                    days: words.count("days", time.daysLeft),
                  })}
                />
              </p>
              <Go to={href("collect")}>{t("time.see")}</Go>
            </>
          ),
        };
      case "notThere":
        return {
          title: t("time.notThere"),
          body: (
            <>
              <p>{t("time.notThere.body")}</p>
              <Go to={href("parcel")}>{t("time.see")}</Go>
            </>
          ),
        };
      case "goesBack":
        return seeOrCall(
          t("time.goesBack", { seller: time.seller }),
          t("time.goesBack.body"),
          view,
        );
      case "refused":
        return seeOrCall(t("time.refused"), t("time.refused.body", { shop: time.shop }), view);
      case "inDoubt":
        return seeOrCall(t("time.inDoubt"), t("time.inDoubt.body"), view);
    }
  },
});
