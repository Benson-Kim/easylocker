import type { ReactNode } from "react";

import { closingWords, dayName, isTomorrow, type ShopNow, shopAt, shopLine } from "../hours";
import { definePage, type Shown } from "../page";
import {
  Actions,
  Box,
  CallUs,
  Facts,
  Go,
  Lead,
  Note,
  Rich,
  SaidPaid,
  Steps,
  TextLink,
} from "../parts";
import type { Collection, Shop } from "../port";
import type { View } from "../view";
import { localClock, parcelDigits, type Words } from "../words";

/** What is read out at the counter. The last four digits of the phone are never shown. */
export function TellStaff({ number, words }: { number: string; words: Words }) {
  const { t, runs } = words;
  const { start, end } = parcelDigits(number);
  return (
    <Box title={t("collect.tell")}>
      <Steps
        steps={[
          [
            t("collect.tell.number"),
            <Rich key="number" runs={runs("collect.tell.number.note", { start, end })} />,
          ],
          [t("collect.tell.digits"), t("collect.tell.digits.note")],
          [t("collect.tell.code"), t("collect.tell.code.note")],
        ]}
      />
      <p>{t("collect.tell.only")}</p>
    </Box>
  );
}

/** Whether it still opens today, before or after a pause. */
const opensToday = ({ opensAt }: ShopNow, now: number) =>
  opensAt !== null && opensAt.date === localClock(now).date;

function todayWords(shop: ShopNow, now: number, { t, hours }: Words): string {
  if (!shop.today || shop.today.length === 0) return t("collect.closedAllDay");
  const said = { hours: hours(shop.today) };
  if (shop.isOpen) return t("collect.isOpen", said);
  return t(opensToday(shop, now) ? "collect.opensLater" : "collect.wasOpen", said);
}

const mapLink = ({ name, area }: Shop) => `geo:0,0?q=${encodeURIComponent(`${name}, ${area}`)}`;

const DAYS_SHOWN = 2;

function Where({ collection, view }: { collection: Collection; view: View }) {
  const { words, now } = view;
  const { t } = words;
  const { shop, days, collectBy, daysLeft } = collection;
  const shopNow = shopAt(days, now);
  const later = shopNow.later.slice(0, DAYS_SHOWN);
  return (
    <Box title={shop.name}>
      <Facts
        facts={[
          [t("collect.where"), shopLine(shop)],
          [t("collect.openToday"), todayWords(shopNow, now, words)],
          later.length > 0
            ? [
                t("collect.nextDays"),
                later.map((day) => (
                  <p key={day.date}>
                    {t(day.isHoliday ? "collect.dayHoliday" : "collect.day", {
                      day: dayName(day, words),
                      hours: words.hours(day.hours) || t("collect.closed"),
                    })}
                  </p>
                )),
              ]
            : null,
          [
            t("collect.lastDay"),
            collectBy === null
              ? t("collect.lastDay.still", { left: words.count("days", daysLeft ?? 0) })
              : words.isSameDay(collectBy, now)
                ? t("collect.lastDay.today", { time: words.time(collectBy) })
                : words.moment(collectBy),
          ],
        ]}
      />
      <TextLink to={mapLink(shop)} icon="pin">
        {t("collect.map")}
      </TextLink>
    </Box>
  );
}

function ClosedNote({ collection, view }: { collection: Collection; view: View }): ReactNode {
  const { words, now } = view;
  const { t, runs } = words;
  const shop = shopAt(collection.days, now);
  const { today, isOpen, next } = shop;
  if (isOpen || !today) return null;
  const opensLater = opensToday(shop, now);
  const nextDay = next && (isTomorrow(next, now) ? t("tomorrow") : dayName(next, words));
  const opensAt = shop.opensAt ? words.hour(shop.opensAt.time) : "";
  if (today.length === 0) {
    return (
      <Note
        tone="attention"
        icon="calendar"
        title={t("collect.closedToday", { day: words.day(now) })}
      >
        <p>
          {next
            ? `${t("collect.closedToday.opens", { day: dayName(next, words), time: opensAt })} `
            : ""}
          {collection.isLaterForClosing && collection.collectBy !== null ? (
            <Rich
              runs={runs("collect.closedToday.moved", { when: words.moment(collection.collectBy) })}
            />
          ) : null}
        </p>
      </Note>
    );
  }
  const title = opensLater
    ? t("collect.closedNow.later", { time: opensAt })
    : nextDay
      ? t("collect.closedNow", { day: nextDay, time: opensAt })
      : t("collect.closedNow.noDay");
  return (
    <Note tone="attention" icon="clock" title={title}>
      {!opensLater && next?.isHoliday ? (
        <p>
          {t("collect.closedNow.holiday", {
            day: dayName(next, words),
            hours: words.hours(next.hours),
          })}
        </p>
      ) : null}
    </Note>
  );
}

function doNotGo(collection: Collection, view: View): Shown | null {
  const { words, now } = view;
  const { t } = words;
  const { trouble, shop } = collection;
  if (collection.isCodeLocked) {
    return {
      title: t("parcel.locked.title", { place: shop.name }),
      body: (
        <>
          <p>{t("code.locked.body")}</p>
          <p>{t("code.locked.call")}</p>
          <CallUs words={words} />
        </>
      ),
    };
  }
  if (trouble?.kind !== "outOfUse") return null;
  return {
    title: t("collect.titleDoNotGo", { place: shop.name }),
    body: (
      <>
        <Note tone="failed" icon="tool" title={t("collect.outOfUse")}>
          <p>{t("collect.outOfUse.body")}</p>
        </Note>
        <Facts
          facts={[
            [t("collect.daysLeft"), words.count("days", trouble.daysLeft)],
            [t("collect.told"), words.recent(trouble.since, now)],
          ]}
        />
        <CallUs words={words} look="plain" />
      </>
    ),
  };
}

export const collectPage = definePage<Collection>({
  id: "collect",
  needs: "reader",
  load: (port) => port.collection(),
  offline: ({ asOf }, { words }) => words.runs("offline.known", { time: words.time(asOf) }),
  failed: { load: ["failed.load.title", "collect.failed.body"] },
  show: (collection, view) => {
    const { words, href, now } = view;
    const { t, runs } = words;
    const { shop, toPay, saidPaid, days, collectBy, trouble } = collection;
    const stop = doNotGo(collection, view);
    if (stop) return stop;
    const place = shop.name;
    const isLastDay = collectBy !== null && words.isSameDay(collectBy, now);
    const { isOpen, closesAt } = shopAt(days, now);
    return {
      title: t(
        toPay ? "collect.titlePay" : isLastDay && isOpen ? "collect.titleToday" : "collect.title",
        { place },
      ),
      body: (
        <>
          {isOpen && !isLastDay && !toPay && trouble === null ? (
            <Lead>
              {`${shopLine(shop)}. `}
              <b>
                {closesAt
                  ? t("collect.openNow", { closes: closingWords(closesAt, now, words) })
                  : t("collect.openAlways")}
              </b>
            </Lead>
          ) : null}
          {trouble?.kind === "noNetwork" ? (
            <Note tone="neutral" icon="offline" title={t("collect.noNetwork")}>
              <p>{t("collect.noNetwork.body", { when: words.recent(trouble.heardAt, now) })}</p>
            </Note>
          ) : null}
          <ClosedNote collection={collection} view={view} />
          {isLastDay ? (
            <Note
              tone="attention"
              icon="hourglass"
              title={t("collect.lastDayNotice", { time: words.time(collectBy) })}
            >
              <p>{t("collect.lastDayNotice.body")}</p>
            </Note>
          ) : null}
          {saidPaid ? (
            <SaidPaid amount={saidPaid} seller={collection.seller} words={words} />
          ) : null}
          {collection.mayLookInside ? null : (
            <Note tone="neutral" icon="eye" title={t("collect.sealed")}>
              <p>{t("collect.sealed.body")}</p>
            </Note>
          )}
          {toPay && !collection.mayLookInside ? (
            <Note
              tone="neutral"
              icon="wallet"
              title={t("parcel.pay.title", { amount: words.money(toPay) })}
            >
              <p>{t("collect.pay.body")}</p>
              <TextLink to={href("payment")}>{t("parcel.pay.how")}</TextLink>
            </Note>
          ) : null}
          {toPay && collection.mayLookInside ? (
            <>
              <Note tone="neutral" icon="eye" title={t("collect.look")}>
                <p>{t("collect.look.body")}</p>
              </Note>
              <Lead>
                <Rich runs={runs("collect.look.pay", { amount: words.money(toPay) })} />
              </Lead>
              <TextLink to={href("payment")}>{t("parcel.pay.how")}</TextLink>
            </>
          ) : null}
          <TellStaff number={collection.number} words={words} />
          <Actions>
            <Go to={href("code")} look="main" icon="message">
              {t("parcel.codeAgain")}
            </Go>
            {isLastDay && collection.mayAskForTime ? (
              <Go to={href("time")} icon="calendar">
                {t("parcel.lastDay.ask")}
              </Go>
            ) : null}
          </Actions>
          <Where collection={collection} view={view} />
          {(collection.mayAskForTime && !isLastDay) || collection.maySendSomeone ? (
            <Box title={t("parcel.else")}>
              <div className="col stack">
                {collection.mayAskForTime && !isLastDay ? (
                  <TextLink to={href("time")}>{t("parcel.moreTime")}</TextLink>
                ) : null}
                {collection.maySendSomeone ? (
                  <TextLink to={href("someone")}>{t("parcel.someone")}</TextLink>
                ) : null}
              </div>
            </Box>
          ) : null}
        </>
      ),
    };
  },
});
