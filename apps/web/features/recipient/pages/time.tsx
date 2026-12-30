import { definePage } from "../page";
import { Actions, Ask, Box, CallUs, Done, Facts, Go, Press, Rich } from "../parts";
import type { MoreTime } from "../port";
import type { View } from "../view";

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

export const timePage = definePage<MoreTime>({
  id: "time",
  needs: "owner",
  load: (port) => port.moreTime(),
  offline: (_, { words }) => words.runs("time.offline"),
  failed: { save: ["time.failed.title", "time.failed.body"] },
  acts: {
    ask: async ({ port, key }) => {
      await port.askForTime(key);
      return { go: "time" };
    },
  },
  show: (time, view) => {
    const { words, href } = view;
    const { t, runs, moment } = words;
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
                <Actions>
                  <Press action="ask" look="main">
                    {t("time.yes", { weekday: words.weekday(time.newLastDay) })}
                  </Press>
                  <Go to={href("parcel")}>{t("time.no")}</Go>
                </Actions>
              </Ask>
              <p>{t("time.once")}</p>
            </>
          ),
        };
      case "given":
        return {
          title: t("time.given", { when: moment(time.until) }),
          mark: <Done />,
          body: (
            <>
              <p>{t("time.given.body", { shop: time.shop })}</p>
              <p>{t("smsSame")}</p>
              <Go to={href("collect")} look="main">
                {t("parcel.howToCollect")}
              </Go>
            </>
          ),
        };
      case "noSpace":
        return {
          title: t("time.noSpace"),
          body: (
            <>
              <p>
                <Rich
                  runs={runs("time.noSpace.body", { shop: time.shop, when: moment(time.lastDay) })}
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
    }
  },
});
