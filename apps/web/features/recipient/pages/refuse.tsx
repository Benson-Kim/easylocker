import { definePage, type Shown } from "../page";
import { Actions, Ask, Box, CallUs, Done, Facts, Go, Note, Press, Reference, Tag } from "../parts";
import type { Refusal } from "../port";
import { statusTag } from "../statusTag";
import type { View } from "../view";
import { parcelDigits } from "../words";
import { seeNames, WhoSentIt } from "./names";

/** Shown until the server knows. Pressing again would not help, so nothing asks for it. */
export function refusalUnknown(sentAt: number, reference: string | null, view: View): Shown {
  const { words, href, now } = view;
  const { t } = words;
  return {
    title: t("refuse.unknown"),
    body: (
      <>
        <div>
          <Tag {...statusTag("UNKNOWN")}>{t("status.UNKNOWN")}</Tag>
        </div>
        <p>{t("refuse.unknown.body", { time: words.recent(sentAt, now) })}</p>
        <p>{t("refuse.unknown.sms")}</p>
        {reference === null ? null : <Reference code={reference} at={sentAt} words={words} />}
        <Actions>
          <Go to={href("refuse")} look="main" icon="again">
            {t("checkAgain")}
          </Go>
          <CallUs words={words} look="plain" />
        </Actions>
      </>
    ),
  };
}

const names = seeNames("refuse");

export const refusePage = definePage<Refusal>({
  id: "refuse",
  needs: "owner",
  load: (port) => port.refusal(),
  offline: (_, { words }) => words.runs("refuse.offline"),
  acts: {
    notOrdered: async ({ port, key }) => {
      await port.refuseParcel("notOrdered", key);
      return { go: "refuse" };
    },
    changedMind: async ({ port, key }) => {
      await port.refuseParcel("changedMind", key);
      return { go: "refuse" };
    },
    ...names.acts,
  },
  phoneActs: { notOrdered: "refuse", changedMind: "refuse", ...names.phoneActs },
  show: (refusal, view) => {
    const { words, href, now } = view;
    const { t } = words;
    switch (refusal.kind) {
      case "open": {
        const isAtShop = refusal.at === "shop";
        return {
          title: t(isAtShop ? "refuse.titleShop" : "refuse.title"),
          body: (
            <>
              <Facts
                facts={[
                  refusal.seller === null ? null : [t("parcel.from"), refusal.seller],
                  refusal.contents === null ? null : [t("parcel.what"), refusal.contents],
                  [t("find.number"), parcelDigits(refusal.number).whole],
                ]}
              />
              {refusal.seller === null ? <WhoSentIt view={view} /> : null}
              <Note
                tone="attention"
                icon="warning"
                title={t(isAtShop ? "refuse.warningShop" : "refuse.warning")}
              >
                <p>
                  {t(isAtShop ? "refuse.warningShop.body" : "refuse.warning.body", {
                    seller: refusal.seller,
                  })}
                </p>
              </Note>
              <Ask view={view}>
                <Actions>
                  <Press action="notOrdered" look="risky">
                    {t(isAtShop ? "refuse.notOrdered" : "refuse.yes")}
                  </Press>
                  {isAtShop ? (
                    <Press action="changedMind" look="risky">
                      {t("refuse.changedMind")}
                    </Press>
                  ) : null}
                  <Go to={href("parcel")}>{t("refuse.no")}</Go>
                </Actions>
              </Ask>
              <p>{t("refuse.home")}</p>
              <p>{t("proof.before")}</p>
            </>
          ),
        };
      }
      case "refused":
        return {
          title: t(refusal.isSent ? "refuse.doneShop" : "refuse.done"),
          mark: <Done />,
          body: (
            <>
              <p>
                {t(refusal.isSent ? "refuse.doneShop.body" : "refuse.done.body", {
                  number: parcelDigits(refusal.number).end,
                  seller: refusal.seller,
                  when: words.recent(refusal.at, now),
                })}
              </p>
              <p>{t("smsSame")}</p>
              <p>{t("refuse.done.often")}</p>
              <CallUs words={words} look="plain" />
            </>
          ),
        };
      case "tooLate":
        return {
          title: t("refuse.late"),
          body: (
            <>
              <p>{t("refuse.late.body")}</p>
              <Box title={t("refuse.late.how")}>
                <p>
                  <b>{t("refuse.late.shop")}</b>
                </p>
                <p>{t("refuse.late.shop.body")}</p>
                <p>
                  <b>{t("refuse.late.rider")}</b>
                </p>
                <p>{t("refuse.late.rider.body")}</p>
              </Box>
              <p>{t("refuse.late.back", { seller: refusal.seller })}</p>
              <CallUs words={words} label="refuse.late.call" />
            </>
          ),
        };
      case "alreadyCancelled":
        return {
          title: t("refuse.already"),
          body: (
            <>
              <p>{t("refuse.already.body", { when: words.moment(refusal.at) })}</p>
              <Go to={href("parcel")}>{t("seeParcel")}</Go>
            </>
          ),
        };
      case "unknown":
        return refusalUnknown(refusal.sentAt, refusal.reference, view);
    }
  },
});
