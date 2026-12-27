import type { ReactNode } from "react";

import { lastHour } from "../hours";
import { definePage, type Shown, wrong } from "../page";
import { Actions, Ask, Box, CallUs, Done, Facts, Go, Icon, Note, Press } from "../parts";
import type { OtherPlace, ShopOption } from "../port";
import type { View } from "../view";
import type { Words } from "../words";

type Asking = Extract<OtherPlace, { kind: "asking" }>;

const METRES_PER_KM = 1_000;

function farWords(metres: number, from: string, { t }: Words): string {
  return metres < METRES_PER_KM
    ? t("place.far.metres", { count: metres, from })
    : t("place.far.km", { count: Math.round(metres / 100) / 10, from });
}

function untilWords({ hours }: ShopOption, words: Words): string {
  const closes = lastHour(hours);
  if (closes) return words.t("place.openUntil", { closes: words.hour(closes) });
  return words.t(hours.length > 0 ? "place.openAllDay" : "parcel.open.closedToday");
}

function list(names: readonly string[], { t }: Words): string {
  return names.reduce((said, name) => t("and", { one: said, two: name }));
}

function Why({ place, view }: { place: Asking; view: View }): ReactNode {
  const { t } = view.words;
  const { reason, from, hub, justFilledUp } = place;
  if (justFilledUp !== null) {
    return (
      <Note tone="attention" icon="shop" title={t("place.filled", { shop: justFilledUp })} isNews>
        <p>{t("place.filled.body")}</p>
      </Note>
    );
  }
  switch (reason) {
    case "SHOP_FULL":
      return (
        <Note tone="attention" icon="shop" title={t("place.full", { shop: from })}>
          <p>{t("place.full.body")}</p>
        </Note>
      );
    case "SHOP_CLOSED":
      return (
        <Note tone="failed" icon="tool" title={t("place.closed", { shop: from })}>
          <p>{hub ? t("place.closed.body", { hub }) : t("place.closed.short")}</p>
        </Note>
      );
    case "PERSON_ASKED":
      return <p>{t("place.asked.body", { shop: from })}</p>;
    case "FROM_DOOR":
      return <p>{t("place.door.body", { near: from })}</p>;
  }
}

/** Where we asked, a no is an answer. Where the person asked, it is only a way back. */
function No({ reason, view }: { reason: Asking["reason"]; view: View }) {
  const { t } = view.words;
  switch (reason) {
    case "SHOP_FULL":
      return <Press action="keep">{t("place.no.keep")}</Press>;
    case "SHOP_CLOSED":
      return <Press action="sendBack">{t("place.no.back")}</Press>;
    case "PERSON_ASKED":
      return <Go to={view.href("parcel")}>{t("place.no.leave")}</Go>;
    case "FROM_DOOR":
      return <Go to={view.href("parcel")}>{t("place.no.door")}</Go>;
  }
}

/** One place at a time, so that a yes is a yes to the place on the button. */
function asking(place: Asking, view: View): Shown {
  const { words, href, step } = view;
  const { t } = words;
  const { options, from, reason, toPay, askedOn, justFilledUp } = place;
  const shop = options.find(({ id }) => id === step.shop) ?? options[0];
  const others = options.filter((option) => option !== shop);
  const isWaiting = reason === "SHOP_FULL" && askedOn.length > 1 && justFilledUp === null;
  const isAsked = reason === "PERSON_ASKED" || reason === "FROM_DOOR";
  const days = list(
    askedOn.map((at) => words.day(at)),
    words,
  );
  return {
    title:
      isWaiting && step.shop === undefined
        ? t("place.waiting")
        : t(isAsked ? "place.askSend" : "place.ask", { shop: shop.name }),
    body: (
      <>
        {isWaiting ? (
          <p>{t("place.waiting.body", { days, shop: from })}</p>
        ) : (
          <Why place={place} view={view} />
        )}
        {toPay ? (
          <Note tone="neutral" icon="wallet" title={t("place.staffOnly")}>
            <p>{t("place.staffOnly.body", { amount: words.money(toPay) })}</p>
          </Note>
        ) : null}
        <Box title={shop.name}>
          <Facts
            facts={[
              [t("place.far"), farWords(shop.metres, from, words)],
              [t("parcel.open"), untilWords(shop, words)],
              [t("place.kind"), t(`place.kind.${shop.staffedBy}`)],
            ]}
          />
        </Box>
        <p>{t("place.code")}</p>
        <Ask view={view}>
          <input type="hidden" name="shop" value={shop.id} />
          <Actions>
            <Press action="yes" look="main">
              {t("place.yes", { shop: shop.name })}
            </Press>
            <No reason={reason} view={view} />
          </Actions>
        </Ask>
        {others.length > 0 ? (
          <Box title={t("place.others")}>
            <ul className="col near">
              {others.map((option) => (
                <li key={option.id}>
                  <a className="option" href={href("place", { shop: option.id })}>
                    <span>
                      <b>{option.name}</b>
                      <span>{farWords(option.metres, from, words)}</span>
                      <span>{untilWords(option, words)}</span>
                    </span>
                    <Icon name="next" />
                  </a>
                </li>
              ))}
            </ul>
          </Box>
        ) : null}
      </>
    ),
  };
}

export const placePage = definePage<OtherPlace>({
  id: "place",
  needs: "owner",
  load: (port) => port.otherPlace(),
  offline: (_, { words }) => words.runs("place.offline"),
  failed: { save: ["failed.save.title", "place.failed.body"] },
  acts: {
    yes: async ({ port, form, key, view }) => {
      const shop = form.text("shop");
      if (shop === "") return wrong("shop", view.words.t("chooseOne"));
      await port.answerPlace({ shop }, key);
      return { go: "place" };
    },
    keep: async ({ port, key }) => {
      await port.answerPlace("keep", key);
      return { go: "place" };
    },
    sendBack: async ({ port, key }) => {
      await port.answerPlace("sendBack", key);
      return { go: "parcel" };
    },
  },
  show: (place, view) => {
    const { words, href, now } = view;
    const { t } = words;
    switch (place.kind) {
      case "asking":
        return asking(place, view);
      case "moving": {
        const { to, from, town, saidAt, isFromDoor } = place;
        return {
          title: t("place.done", { shop: to.name }),
          mark: <Done />,
          body: (
            <>
              <p>
                {t(isFromDoor ? "place.done.doorBody" : "place.done.body", {
                  time: words.recent(saidAt, now),
                })}
              </p>
              <Facts
                facts={[
                  [
                    t("collect.where"),
                    t("place.done.where", {
                      area: `${to.area}, ${town}`,
                      far: farWords(to.metres, from, words),
                    }),
                  ],
                  [t("parcel.open"), words.hours(to.hours) || t("parcel.open.closedToday")],
                ]}
              />
              <Note tone="attention" icon="clock" title={t("place.notYet")}>
                <p>{t("place.notYet.body")}</p>
              </Note>
            </>
          ),
        };
      }
      case "kept":
        return {
          title: t("place.kept"),
          body: (
            <>
              <p>{t("place.kept.body", { hub: place.hub, shop: place.shop })}</p>
              <Note tone="attention" icon="clock" title={t("place.kept.days")}>
                <p>{t("place.kept.again", { day: words.day(place.askAgainOn) })}</p>
              </Note>
              <Go to={href("place", { step: "again" })}>{t("place.kept.change")}</Go>
            </>
          ),
        };
      case "noPlace":
        return {
          title: t("place.none"),
          body: (
            <>
              <p>{t("place.none.body", { hub: place.hub })}</p>
              <Ask view={view}>
                <Actions>
                  <CallUs words={words} />
                  <Press action="keep">{t("place.none.keep")}</Press>
                </Actions>
              </Ask>
            </>
          ),
        };
      case "arrived":
        return {
          title: t("place.arrived", { shop: place.shop }),
          body: (
            <>
              <p>{t("place.arrived.body")}</p>
              <Actions>
                <CallUs words={words} label="place.arrived.call" />
                <Go to={href("collect")}>{t("parcel.howToCollect")}</Go>
              </Actions>
            </>
          ),
        };
    }
  },
});
