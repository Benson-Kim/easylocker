import type { ReactNode } from "react";

import { dayName, lastHour, shopAt, shopLine } from "../hours";
import type { RecipientKey } from "../messages.en";
import { definePage } from "../page";
import {
  Actions,
  AsOf,
  Ask,
  Box,
  CallUs,
  Facts,
  Go,
  Note,
  Press,
  Rich,
  Row,
  SaidPaid,
  Tag,
  TextLink,
} from "../parts";
import type { HistoryStep, Parcel, ParcelStatus, ShopDay } from "../port";
import { knownStatus, type Look, statusTag } from "../statusTag";
import type { View } from "../view";
import { seeNames, WhoSentIt } from "./names";
import { parcelDigits, type Run, type Words } from "../words";

interface Told {
  title: string;
  lead?: readonly Run[];
  /** What to do, and what follows if nothing is done. */
  next?: ReactNode;
}

const shopOf = ({ destination }: Parcel) =>
  destination?.kind === "shop" ? destination.shop.name : null;
const doorOf = ({ destination }: Parcel) =>
  destination?.kind === "door" ? destination.address : null;

const lastStep = ({ history }: Parcel, kind: HistoryStep["kind"]) =>
  history.find((step) => step.kind === kind) ?? null;

function ElseLinks({ view }: { view: View }) {
  const { words, href } = view;
  return (
    <Box title={words.t("parcel.else")}>
      <div className="col stack">
        <TextLink to={href("time")}>{words.t("parcel.moreTime")}</TextLink>
        <TextLink to={href("someone")}>{words.t("parcel.someone")}</TextLink>
        <TextLink to={href("refuse")}>{words.t("parcel.notWanted")}</TextLink>
        <TextLink to={href("realSms")}>{words.t("shell.realSms")}</TextLink>
      </div>
    </Box>
  );
}

function beforeItLeaves(parcel: Parcel, view: View): Told {
  const { t, runs } = view.words;
  return {
    title: t("parcel.sending.title", { seller: parcel.seller, contents: parcel.contents }),
    lead: runs(parcel.status === "READY" ? "parcel.ready" : "parcel.booked"),
    next:
      parcel.acceptedAt === null ? (
        <Ask view={view}>
          <Actions>
            <Press action="accept" look="main">
              {t("parcel.right")}
            </Press>
            <Go to={view.href("refuse")}>{t("parcel.notOrdered")}</Go>
          </Actions>
        </Ask>
      ) : (
        <TextLink to={view.href("refuse")}>{t("parcel.notOrdered")}</TextLink>
      ),
  };
}

function missedWords({ missed }: Parcel): RecipientKey {
  if (missed?.reason === "NO_ANSWER" && !missed.hasCallRecord) return "parcel.missed.noRecord";
  return `parcel.missed.${missed?.reason ?? "NO_ANSWER"}`;
}

const WAITS_FOR_US = ["doubt", "denied"];

const OPEN_TO_DENY: readonly string[] = ["told", "doubt"];

/**
 * Whoever holds it can have made it up, so this person hears of it and how to stop it. What was
 * said decides what is shown here, whatever state the parcel is in.
 */
function refused(refusal: NonNullable<Parcel["refusal"]>, parcel: Parcel, view: View): Told {
  const { words, now } = view;
  const { t, runs } = words;
  const { at, kind, objectUntil, mayDeny } = refusal;
  const { seller } = parcel;
  const until = objectUntil !== null && objectUntil > now ? words.recent(objectUntil, now) : null;
  const isDated = kind === "told" && until !== null;
  return {
    title: t(`parcel.refused.${kind}`),
    lead: runs(`parcel.refused.${kind}.lead`, { when: words.recent(at, now), seller }),
    next: (
      <>
        <p>
          <Rich
            runs={
              isDated
                ? runs("parcel.refused.told.until", { until, seller })
                : runs(`parcel.refused.${kind}.body`, { seller })
            }
          />
        </p>
        {mayDeny && OPEN_TO_DENY.includes(kind) ? (
          <Ask view={view}>
            <Actions>
              <Press action="deny" look="main">
                {t("parcel.refused.deny")}
              </Press>
              <CallUs words={words} look="plain" />
            </Actions>
          </Ask>
        ) : (
          <CallUs words={words} {...(WAITS_FOR_US.includes(kind) ? { look: "plain" } : {})} />
        )}
      </>
    ),
  };
}

/** The badge never says less than the title: a place that fell silent is only where it was. */
function badge({ status, refusal, shopSilentSince }: Parcel): readonly [Look, RecipientKey] {
  if (refusal !== null) {
    return WAITS_FOR_US.includes(refusal.kind)
      ? [statusTag("UNKNOWN"), "status.refusalInDoubt"]
      : [{ tone: "attention", icon: "stop" }, "status.refused"];
  }
  const known = knownStatus(status);
  if (known === "AT_POINT" && shopSilentSince !== null) {
    return [statusTag("UNKNOWN"), "status.lastAtPoint"];
  }
  return [statusTag(known), `status.${known}`];
}

function onItsWay(parcel: Parcel, view: View): Told {
  const { words, href, now } = view;
  const { t, runs } = words;
  const shop = shopOf(parcel);
  const door = doorOf(parcel);
  if (parcel.missed) {
    const { at } = parcel.missed;
    return {
      title: t(words.isSameDay(at, now) ? "parcel.missed.title" : "parcel.missed.titlePast"),
      lead: runs(missedWords(parcel), { time: words.recent(at, now) }),
      next: parcel.canOpen.missed ? (
        <Go to={href("missed")} look="main">
          {t("parcel.missed.choose")}
        </Go>
      ) : (
        <p>{t("parcel.missed.next", { seller: parcel.seller })}</p>
      ),
    };
  }
  if (parcel.question === "SHOP_FULL" && shop) {
    return {
      title: t("parcel.question.title"),
      lead: runs("parcel.question.lead", { place: shop }),
      next: (
        <>
          <Go to={href("place")} look="main">
            {t("parcel.question.see")}
          </Go>
          <p>{t("parcel.question.wait")}</p>
        </>
      ),
    };
  }
  if (parcel.question === "ADDRESS" && door) {
    return {
      title: t("parcel.address.title"),
      lead: [{ text: `${door.near}, ${door.area}`, isStrong: false }],
      next: (
        <Ask view={view}>
          <Actions>
            <Press action="confirmDoor" look="main">
              {t("parcel.right")}
            </Press>
            <Go to={href("door", { step: "correct" })} icon="edit">
              {t("parcel.address.correct")}
            </Go>
          </Actions>
        </Ask>
      ),
    };
  }
  if (parcel.isLate) {
    return {
      title: t("parcel.late.title"),
      lead:
        parcel.expectedOn === null
          ? runs("parcel.late.noDay")
          : runs("parcel.late.lead", { day: words.day(parcel.expectedOn) }),
      next: (
        <Note tone="attention" icon="clock" title={t("parcel.late.notice")}>
          <p>{t("parcel.late.body")}</p>
        </Note>
      ),
    };
  }
  const kind = shop ? "shop" : "door";
  const town = parcel.status === "AT_HUB" ? (lastStep(parcel, "AT_HUB")?.town ?? null) : null;
  const names = { place: shop ?? "", town: town ?? "" };
  return {
    title: t(town ? `parcel.hub.${kind}` : `parcel.onWay.${kind}`, names),
    lead:
      parcel.expectedOn === null
        ? runs(`parcel.noDay.${kind}`)
        : runs(`parcel.expected.${kind}`, { day: words.day(parcel.expectedOn) }),
    next: <p>{t("parcel.nothingToDo")}</p>,
  };
}

function atShop(parcel: Parcel, view: View): Told {
  const { words, href, now } = view;
  const { t, runs } = words;
  const place = shopOf(parcel) ?? "";
  const { collectBy, toPay, saidPaid, destination, shopSilentSince } = parcel;
  if (parcel.isShopOut) {
    return {
      title: t("collect.titleDoNotGo", { place }),
      lead: runs("collect.outOfUse"),
      next: (
        <>
          <p>{t("collect.outOfUse.body")}</p>
          <Go to={href("collect")} look="main">
            {t("parcel.out.time")}
          </Go>
        </>
      ),
    };
  }
  if (parcel.isCodeLocked) {
    return {
      title: t("parcel.locked.title", { place }),
      lead: runs("code.locked"),
      next: (
        <>
          <p>{t("code.locked.body")}</p>
          <p>{t("code.locked.call")}</p>
          <CallUs words={words} />
        </>
      ),
    };
  }
  const isLastDay = collectBy !== null && words.isSameDay(collectBy, now);
  const collect = (
    <Go to={href("collect")} look="main">
      {t("parcel.howToCollect")}
    </Go>
  );
  const pay = saidPaid ? (
    <SaidPaid amount={saidPaid} seller={parcel.seller} words={words} />
  ) : toPay ? (
    <Note
      tone="neutral"
      icon="wallet"
      title={t("parcel.pay.title", { amount: words.money(toPay) })}
    >
      <p>{t("parcel.pay.body")}</p>
    </Note>
  ) : null;
  if (isLastDay) {
    const days = destination?.kind === "shop" ? destination.days : [];
    const closes = lastHour(shopAt(days, now).today ?? []);
    const ends = words.time(collectBy);
    return {
      title: t("parcel.lastDay.title"),
      lead: closes
        ? runs("parcel.lastDay.lead", { place, closes: words.hour(closes), ends })
        : runs("parcel.lastDay.leadClosed", { ends }),
      next: (
        <>
          {pay}
          <Actions>
            {collect}
            <Go to={href("time")} icon="calendar">
              {t("parcel.lastDay.ask")}
            </Go>
          </Actions>
          <p>{t("parcel.lastDay.after", { seller: parcel.seller })}</p>
        </>
      ),
    };
  }
  const lead =
    collectBy === null
      ? runs("parcel.timeStandsStill")
      : runs("parcel.collectBy", { when: words.moment(collectBy) });
  if (shopSilentSince !== null) {
    return {
      title: t("parcel.was.title", { place }),
      lead,
      next: (
        <>
          <Note
            tone="neutral"
            icon="clock"
            title={t("parcel.silent.title", { when: words.recent(shopSilentSince, now) })}
          >
            <p>{t("parcel.silent.body")}</p>
          </Note>
          {pay}
          <Actions>
            <Go to={href("parcel")} icon="again">
              {t("checkAgain")}
            </Go>
            {collect}
          </Actions>
        </>
      ),
    };
  }
  return {
    title: t("parcel.at.title", { place }),
    lead,
    next: (
      <>
        {pay}
        <Actions>
          {collect}
          <Go to={href("code")} icon="message">
            {t("parcel.codeAgain")}
          </Go>
        </Actions>
        <ElseLinks view={view} />
      </>
    ),
  };
}

function handedOver(parcel: Parcel, { words, href }: View): Told {
  const { t, runs } = words;
  const step = lastStep(parcel, "HANDED_OVER");
  const lead = !step
    ? undefined
    : step.place
      ? runs("parcel.delivered.lead", { place: step.place, when: words.moment(step.at) })
      : runs("parcel.delivered.leadDoor", { when: words.moment(step.at) });
  return {
    title: t("parcel.delivered.title"),
    ...(lead ? { lead } : {}),
    next: (
      <>
        <p>{t("code.meaning")}</p>
        <Actions>
          {parcel.hasReport ? (
            <Go to={href("myReport")}>{t("parcel.seeReport")}</Go>
          ) : (
            <>
              <Go to={href("report", { step: "not-me" })}>{t("parcel.delivered.notMe")}</Go>
              <Go to={href("report")}>{t("parcel.delivered.wrong")}</Go>
            </>
          )}
        </Actions>
      </>
    ),
  };
}

function MyReportOrANewOne({ hasReport, view }: { hasReport: boolean; view: View }) {
  const { words, href } = view;
  return hasReport ? (
    <Go to={href("myReport")} look="main">
      {words.t("parcel.seeReport")}
    </Go>
  ) : (
    <Actions>
      <Go to={href("report")} look="main">
        {words.t("parcel.wrong")}
      </Go>
      <CallUs words={words} look="plain" />
    </Actions>
  );
}

/** Where the page says it already, it is not said again at the end. */
const ASKED_ABOVE: readonly ParcelStatus[] = ["DELIVERED", "DISPUTED", "LOST", "DAMAGED"];

/** One plain sentence first: where it is, and what to do. */
export function tell(parcel: Parcel, view: View): Told {
  const { words, now } = view;
  const { t, runs } = words;
  const { seller, collectBy } = parcel;
  const shop = shopOf(parcel);
  const wasRefused = lastStep(parcel, "REFUSED");
  if (parcel.refusal !== null) return refused(parcel.refusal, parcel, view);
  switch (knownStatus(parcel.status)) {
    case "BOOKED":
    case "READY":
      return beforeItLeaves(parcel, view);
    case "IN_TRANSIT":
    case "AT_HUB":
      return onItsWay(parcel, view);
    case "OUT_FOR_DELIVERY": {
      const door = doorOf(parcel);
      return {
        title: parcel.riderName
          ? t("parcel.out.title", { rider: parcel.riderName })
          : t("parcel.out.titleNoName"),
        ...(door ? { lead: runs("parcel.out.lead", { near: door.near }) } : {}),
        next: (
          <Actions>
            {parcel.canOpen.rider ? (
              <Go to={view.href("rider")} look="main">
                {t("parcel.out.see")}
              </Go>
            ) : null}
            <Go to={view.href("code")} icon="message">
              {t("parcel.codeAgain")}
            </Go>
          </Actions>
        ),
      };
    }
    case "AT_POINT":
      return atShop(parcel, view);
    case "DELIVERED":
      return handedOver(parcel, view);
    case "DISPUTED":
      return {
        title: t("parcel.disputed.title"),
        lead: runs("parcel.disputed.lead"),
        next: <MyReportOrANewOne hasReport={parcel.hasReport} view={view} />,
      };
    case "EXPIRED":
      return {
        title: t("parcel.expired.title"),
        lead:
          collectBy !== null && shop
            ? runs("parcel.expired.lead", { when: words.moment(collectBy), place: shop })
            : runs("parcel.expired.leadShort"),
        next: (
          <>
            <p>{t("parcel.expired.body", { seller })}</p>
            <CallUs words={words} />
          </>
        ),
      };
    case "RETURNING":
      return {
        title: t("parcel.returning.title", { seller }),
        ...(collectBy !== null && collectBy < now
          ? { lead: runs("parcel.returning.lead", { day: words.day(collectBy) }) }
          : {}),
        next: (
          <>
            {wasRefused ? (
              <>
                <p>{t("parcel.returning.refused", { when: words.moment(wasRefused.at) })}</p>
                <CallUs words={words} look="plain" />
              </>
            ) : null}
            <p>{t("parcel.back.ask", { seller })}</p>
          </>
        ),
      };
    case "RETURNED": {
      const step = lastStep(parcel, "BACK_WITH_SELLER");
      return {
        title: t("parcel.returned.title", { seller }),
        ...(step ? { lead: runs("parcel.returned.lead", { when: words.moment(step.at) }) } : {}),
        next: <p>{t("parcel.back.ask", { seller })}</p>,
      };
    }
    case "IN_CUSTODY":
      return {
        title: t("parcel.held.title"),
        lead: runs("parcel.held.lead"),
        next: (
          <>
            <p>{t("parcel.held.body")}</p>
            <CallUs words={words} />
          </>
        ),
      };
    case "CANCELLED":
      return {
        title: t("parcel.cancelled.title"),
        lead: runs("parcel.cancelled.lead"),
        next: <p>{t("parcel.cancelled.body", { seller })}</p>,
      };
    case "LOST":
    case "DAMAGED": {
      const kind = parcel.status === "LOST" ? "lost" : "damaged";
      return {
        title: t(`parcel.${kind}.title`),
        lead: runs(`parcel.${kind}.lead`, { seller }),
        next: (
          <>
            <MyReportOrANewOne hasReport={parcel.hasReport} view={view} />
            <p>{t("parcel.lost.body", { seller })}</p>
          </>
        ),
      };
    }
    case "DISPOSED":
      return {
        title: t("parcel.disposed.title"),
        lead: runs("parcel.disposed.lead"),
        next: (
          <>
            <p>{t("parcel.disposed.body")}</p>
            <CallUs words={words} />
          </>
        ),
      };
    case "UNKNOWN":
      return shop
        ? {
            title: t("parcel.maybe.title", { place: shop }),
            lead: runs("parcel.maybe.lead"),
            next: <CallUs words={words} />,
          }
        : {
            title: t("parcel.unknown.title"),
            lead: runs("parcel.unknown.lead"),
            next: <p>{t("parcel.nothingToDo")}</p>,
          };
  }
}

function openWords(days: readonly ShopDay[], now: number, words: Words): string {
  const { t } = words;
  const { today, later } = shopAt(days, now);
  const closes = lastHour(today ?? []);
  const openToday = closes
    ? t("parcel.open.today", { closes: words.hour(closes) })
    : t(today && today.length > 0 ? "parcel.open.allDay" : "parcel.open.closedToday");
  const holiday = later.find((day) => day.isHoliday);
  return [
    openToday,
    holiday &&
      (holiday.hours.length > 0
        ? t("parcel.open.holiday", {
            day: dayName(holiday, words),
            hours: words.hours(holiday.hours),
          })
        : t("parcel.open.holidayClosed", { day: dayName(holiday, words) })),
  ]
    .filter(Boolean)
    .join(" ");
}

/** The place matters only while the parcel can still get there. */
const isUnderway = ({ status, refusal }: Parcel) =>
  refusal !== null ||
  ["BOOKED", "READY", "IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "AT_POINT", "UNKNOWN"].includes(
    knownStatus(status),
  );

function About({ parcel, view }: { parcel: Parcel; view: View }) {
  const { words, now } = view;
  const { t } = words;
  const { destination, toPay, saidPaid, seller } = parcel;
  // Refused at the shop it is written down as expired, and still lies there.
  const wasThere = parcel.refusal !== null && parcel.status === "EXPIRED";
  const isThere = parcel.status === "AT_POINT" || wasThere;
  const shop = isUnderway(parcel) && destination?.kind === "shop" ? destination : null;
  const door = isUnderway(parcel) && destination?.kind === "door" ? destination.address : null;
  return (
    <Box title={t("parcel.about")}>
      <Facts
        facts={[
          seller === null ? null : [t("parcel.from"), seller],
          parcel.contents === null ? null : [t("parcel.what"), parcel.contents],
          shop && !isThere
            ? [t("parcel.goingTo"), [shop.shop.name, shop.shop.area].join(", ")]
            : null,
          shop && isThere
            ? [t("parcel.collectAt"), `${shop.shop.name}, ${shopLine(shop.shop)}`]
            : null,
          shop && isThere && !parcel.isShopOut && shop.days.length > 0
            ? [t("parcel.open"), openWords(shop.days, now, words)]
            : null,
          door ? [t("parcel.bringTo"), `${door.near}, ${door.area}`] : null,
          [
            t("parcel.toPay"),
            saidPaid
              ? t("parcel.toPay.said", { amount: words.money(saidPaid), seller })
              : toPay
                ? t("parcel.toPay.seller", { amount: words.money(toPay), seller })
                : t("nothing"),
          ],
          [t("find.number"), parcelDigits(parcel.number).whole],
        ]}
      />
    </Box>
  );
}

function stepWords(step: HistoryStep, { t }: Words): string {
  return t(`history.${step.kind}`, { place: step.place ?? step.town ?? "" });
}

function History({ parcel, words }: { parcel: Parcel; words: Words }) {
  const { t } = words;
  return (
    <Box title={t("parcel.history")}>
      <ol className="past">
        {parcel.history.map((step) => {
          // The title of an arrival already names the shop, so only the town is left to say.
          const isNamed = step.kind === "AT_POINT" || step.kind === "LEFT_FOR";
          const where = [isNamed ? null : step.place, step.town].filter(Boolean).join(", ");
          return (
            <li key={`${step.kind} ${step.at}`} className={step.isBeingConfirmed ? "open" : ""}>
              <span className="rail" aria-hidden="true" />
              <div className="col close">
                <b>{stepWords(step, words)}</b>
                <span className="quiet">
                  {[words.moment(step.at), where].filter(Boolean).join(". ")}
                </span>
                {step.isBeingConfirmed ? (
                  <>
                    <Row>
                      <Tag {...statusTag("UNKNOWN")}>{t("status.UNKNOWN")}</Tag>
                      <b>{t("history.confirming")}</b>
                    </Row>
                    <p>
                      {t(
                        step.kind === "AT_POINT"
                          ? "history.confirming.body"
                          : "history.confirming.other",
                      )}
                    </p>
                  </>
                ) : null}
              </div>
            </li>
          );
        })}
      </ol>
    </Box>
  );
}

const names = seeNames("parcel");

export const parcelPage = definePage<Parcel>({
  id: "parcel",
  needs: "reader",
  load: (port) => port.parcel(),
  offline: ({ asOf }, { words }) => words.runs("offline.known", { time: words.time(asOf) }),
  failed: { load: ["parcel.failed.title", "parcel.failed.body"] },
  readerActs: ["accept", "deny"],
  acts: {
    accept: async ({ port, key }) => {
      await port.acceptParcel(key);
      return { go: "parcel" };
    },
    deny: async ({ port, key }) => {
      await port.denyRefusal(key);
      return { go: "parcel" };
    },
    confirmDoor: async ({ port, key }) => {
      await port.confirmDoor("given", key);
      return { go: "door" };
    },
    ...names.acts,
  },
  phoneActs: names.phoneActs,
  show: (parcel, view) => {
    const { t } = view.words;
    const told = tell(parcel, view);
    const status = knownStatus(parcel.status);
    const [look, label] = badge(parcel);
    const isBeforeItLeaves = status === "BOOKED" || status === "READY";
    const mayMove =
      parcel.canOpen.place &&
      (status === "IN_TRANSIT" || status === "AT_HUB") &&
      parcel.destination?.kind === "shop" &&
      parcel.question === null &&
      !parcel.isLate;
    return {
      title: told.title,
      back: null,
      news:
        isBeforeItLeaves && parcel.acceptedAt !== null ? (
          <Note tone="done" icon="done" title={t("parcel.thanks.title")} isNews>
            <p>{t("parcel.thanks.body")}</p>
          </Note>
        ) : null,
      body: (
        <>
          {told.lead ? (
            <p className="lead">
              <Rich runs={told.lead} />
            </p>
          ) : null}
          <Row>
            <Tag {...look}>{t(label)}</Tag>
            <AsOf at={parcel.asOf} view={view} />
          </Row>
          {told.next}
          {parcel.seller === null ? <WhoSentIt view={view} /> : null}
          <About parcel={parcel} view={view} />
          {parcel.toPay && isUnderway(parcel) ? (
            <TextLink to={view.href("payment")}>{t("parcel.pay.how")}</TextLink>
          ) : null}
          {ASKED_ABOVE.includes(status) ? null : (
            <TextLink to={view.href(parcel.hasReport ? "myReport" : "report")}>
              {t(parcel.hasReport ? "parcel.seeReport" : "parcel.wrong")}
            </TextLink>
          )}
          {mayMove ? <TextLink to={view.href("place")}>{t("parcel.elsewhere")}</TextLink> : null}
          <History parcel={parcel} words={view.words} />
        </>
      ),
    };
  },
});
