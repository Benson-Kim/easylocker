import { definePage, type Shown } from "../page";
import {
  Ask,
  AsOf,
  Box,
  CallUs,
  Done,
  Facts,
  Go,
  Lead,
  Note,
  Press,
  Row,
  Steps,
  Tag,
  TextLink,
} from "../parts";
import type { PaymentClaim, SellerPayment } from "../port";
import { paymentLooks } from "../statusTag";
import type { View } from "../view";
import { seeNames, WhereToPay } from "./names";
import type { Words } from "../words";

function Standing({ payment, view }: { payment: SellerPayment; view: View }) {
  const { status, asOf } = payment;
  if (status === "WAIVED") return null;
  return (
    <Row>
      <Tag {...paymentLooks[status]}>{view.words.t(`pay.${status}`)}</Tag>
      {status === "EXPECTED" ? null : <AsOf at={asOf} view={view} />}
    </Row>
  );
}

function Where({ payment, words }: { payment: SellerPayment; words: Words }) {
  const { t, money } = words;
  const { payTo, amount, seller, at } = payment;
  if (!payTo) {
    return (
      <Note tone="attention" icon="warning" title={t("pay.nowhere", { seller })}>
        <p>{t("pay.nowhere.body", { seller })}</p>
      </Note>
    );
  }
  const { kind, number, endsIn, name } = payTo;
  const big = (text: string) => <span className="big">{text}</span>;
  return (
    <Box title={t(`pay.${kind}.title`)}>
      <Facts
        facts={[
          [t(`pay.${kind}`), big(number ?? t("pay.pochi.ends", { digits: endsIn }))],
          [t("pay.amount"), big(money(amount))],
          name === null ? null : [t("pay.name"), name],
        ]}
      />
      {number === null ? <p>{t(`pay.pochi.whole.${at}`)}</p> : null}
      {name === null ? (
        <Note tone="attention" icon="warning" title={t("pay.noName")}>
          <p>{t("pay.noName.body", { seller })}</p>
        </Note>
      ) : (
        <>
          <p>{t("pay.name.stop")}</p>
          <p>{t("pay.name.typed", { seller })}</p>
        </>
      )}
    </Box>
  );
}

function expected(payment: SellerPayment, view: View): Shown {
  const { t, money } = view.words;
  const { at, seller, when, amount } = payment;
  const standing = <Standing payment={payment} view={view} />;
  if (when !== "now") {
    return {
      title: t("pay.later", { seller, amount: money(amount) }),
      body: (
        <>
          {standing}
          <Lead>{t(`pay.later.${at}`)}</Lead>
          <p>{t("pay.later.where")}</p>
          <p>{t("pay.straight")}</p>
        </>
      ),
    };
  }
  return {
    title: t("pay.title", { seller }),
    body: (
      <>
        {standing}
        <Lead>{t(`pay.when.${at}`)}</Lead>
        {payment.isNameWithheld ? (
          <WhereToPay at={at} amount={amount} view={view} />
        ) : (
          <Where payment={payment} words={view.words} />
        )}
        <Box title={t("pay.how")}>
          <Steps
            steps={[
              [t(`pay.how.go.${at}`), t("pay.how.go.note")],
              [t("pay.how.pay"), t("pay.how.pay.note")],
              [t(`pay.how.tell.${at}`), t(`pay.how.tell.${at}.note`)],
              [t("pay.how.confirm"), t("pay.how.confirm.note")],
            ]}
          />
        </Box>
        <p>{t("pay.straight")}</p>
        {payment.maySayPaid ? (
          <Ask view={view}>
            <p>{t("pay.say.when")}</p>
            <Press action="sayPaid" look="main">
              {t("pay.say")}
            </Press>
          </Ask>
        ) : null}
      </>
    ),
  };
}

function asked({ askedAt, remindedAt, remindAt }: PaymentClaim, { words, now }: View): string {
  const { t } = words;
  const time = askedAt === null ? "" : words.recent(askedAt, now);
  if (askedAt === null) {
    return now < remindAt ? t("pay.asking", { remind: words.time(remindAt) }) : t("pay.notReached");
  }
  return remindedAt === null
    ? t("pay.notAgain.remind", { time, remind: words.time(remindAt) })
    : t("pay.notAgain.reminded", { time, remind: words.recent(remindedAt, now) });
}

function silent(payment: SellerPayment, claim: PaymentClaim, view: View): Shown {
  const { words, now } = view;
  const { t } = words;
  const { seller, at, lastDay } = payment;
  return {
    title: t("pay.silent"),
    body: (
      <>
        <Standing payment={payment} view={view} />
        {claim.isWaitOver ? (
          <Note tone="attention" icon="calendar" title={t("pay.waitOver")}>
            <p>
              {lastDay === null
                ? t("pay.waitOver.bodyShort")
                : t("pay.waitOver.body", { when: words.moment(lastDay) })}
            </p>
          </Note>
        ) : (
          <>
            <Lead>{t(`pay.silent.lead.${at}`)}</Lead>
            <Note tone="neutral" icon="pause" title={t("pay.kept")}>
              <p>{t("pay.kept.body")}</p>
            </Note>
          </>
        )}
        {now < claim.supportAsksAt ? (
          <p>{t("pay.silent.body", { seller, when: words.moment(claim.supportAsksAt) })}</p>
        ) : null}
        <p>{t("pay.keepSms")}</p>
        <CallUs words={words} look={claim.isWaitOver ? "main" : "plain"} />
        {claim.isWaitOver ? <ReportPayment view={view} /> : null}
      </>
    ),
  };
}

function claimed(payment: SellerPayment, view: View): Shown {
  const { words, now } = view;
  const { t } = words;
  const { claim, seller, at, amount } = payment;
  if (claim && now >= claim.waitUntil) return silent(payment, claim, view);
  return {
    title: t("pay.waiting", { seller }),
    body: (
      <>
        <Standing payment={payment} view={view} />
        {claim ? (
          <p>
            {t("pay.waiting.body", {
              time: words.recent(claim.at, now),
              amount: words.money(amount),
            })}
          </p>
        ) : null}
        <Note tone="attention" icon="clock" title={t("pay.notAgain")}>
          {claim ? <p>{asked(claim, view)}</p> : null}
        </Note>
        <Box title={t("pay.next")}>
          <p>
            <b>{t("pay.next.yes")}</b>
          </p>
          <p>{t(`pay.next.yes.${at}`)}</p>
          {claim ? (
            <>
              <p>
                <b>{t("pay.next.none", { time: words.time(claim.waitUntil) })}</b>
              </p>
              <p>{t("pay.next.none.body")}</p>
            </>
          ) : null}
        </Box>
      </>
    ),
  };
}

function ReportPayment({ view: { words, href } }: { view: View }) {
  return <TextLink to={href("report", { about: "PAYMENT" })}>{words.t("pay.report")}</TextLink>;
}

function disputed(payment: SellerPayment, view: View): Shown {
  const { words, now } = view;
  const { t } = words;
  const { seller, at, payTo, lastDay, answeredAt, asOf, maySayPaid } = payment;
  const said = {
    seller,
    time: words.recent(answeredAt ?? asOf, now),
    amount: words.money(payment.amount),
  };
  const number = payTo && (payTo.number ?? t("pay.pochi.ends", { digits: payTo.endsIn }));
  return {
    title: t("pay.disputed", { seller }),
    body: (
      <>
        <Standing payment={payment} view={view} />
        <p>{t("pay.disputed.body", said)}</p>
        <Box title={t("pay.disputed.do")}>
          <Steps
            steps={[
              number
                ? [t("pay.disputed.1"), t("pay.disputed.1.note", { ...said, number })]
                : [t("pay.disputed.1")],
              [t(`pay.disputed.2.${at}`), t(`pay.disputed.2.${at}.note`)],
              [t("pay.disputed.3", said), t("pay.disputed.3.note")],
            ]}
          />
        </Box>
        <Note tone="attention" icon="clock" title={t("pay.disputed.wait")}>
          {lastDay === null ? null : (
            <p>{t("pay.disputed.wait.days", { when: words.moment(lastDay) })}</p>
          )}
        </Note>
        {maySayPaid ? (
          <Ask view={view}>
            <p>{t("pay.say.once")}</p>
            <Press action="sayPaid" look="main">
              {t("pay.say.again")}
            </Press>
          </Ask>
        ) : (
          <p>{t("pay.say.enough")}</p>
        )}
        <CallUs words={words} look={maySayPaid ? "plain" : "main"} />
        <ReportPayment view={view} />
      </>
    ),
  };
}

function backAgain(payment: SellerPayment, view: View): Shown | null {
  const { words, now } = view;
  const { t } = words;
  const { moneyBack, seller } = payment;
  if (!moneyBack) return null;
  const amount = words.money(payment.amount);
  const { saidRepaidAt, isSettled } = moneyBack;
  const [title, body] = isSettled
    ? [t("pay.back.settled"), t("pay.back.settled.body")]
    : saidRepaidAt === null
      ? [t("pay.back"), t("pay.back.body", { seller, amount })]
      : [
          t("pay.back.said", { seller }),
          t("pay.back.said.body", { time: words.recent(saidRepaidAt, now), amount }),
        ];
  return {
    title,
    body: (
      <>
        <p>{body}</p>
        {isSettled ? null : <p>{t("pay.keepSms")}</p>}
        <CallUs words={words} look="plain" />
        {isSettled ? null : <ReportPayment view={view} />}
      </>
    ),
  };
}

const names = seeNames("payment");

export const paymentPage = definePage<SellerPayment>({
  id: "payment",
  needs: "owner",
  load: (port) => port.sellerPayment(),
  offline: ({ asOf }, { words }) => words.runs("pay.offline", { time: words.time(asOf) }),
  failed: { load: ["pay.failed.title", "pay.failed.body"] },
  acts: {
    sayPaid: async ({ port, key }) => {
      await port.sayPaid(key);
      return { go: "payment" };
    },
    ...names.acts,
  },
  phoneActs: names.phoneActs,
  show: (payment, view) => {
    const back = backAgain(payment, view);
    if (back) return back;
    const { words, href, now } = view;
    const { t, money } = words;
    const { seller, at, amount, status, answeredAt, asOf, when } = payment;
    const said = { seller, time: words.recent(answeredAt ?? asOf, now), amount: money(amount) };
    const standing = <Standing payment={payment} view={view} />;
    switch (status) {
      case "EXPECTED":
        return expected(payment, view);
      case "CLAIMED_PAID":
        return claimed(payment, view);
      case "DISPUTED":
        return disputed(payment, view);
      case "CONFIRMED":
        return {
          title: t("pay.confirmed", { seller }),
          mark: <Done />,
          body: (
            <>
              {standing}
              <p>{t(when === "now" ? `pay.confirmed.${at}` : "pay.confirmed.only", said)}</p>
              {when === "now" ? (
                <>
                  <Box title={t(`pay.tell.${at}`)}>
                    <Steps
                      steps={[
                        [t("collect.tell.digits")],
                        [t("collect.tell.code"), t("collect.tell.code.note")],
                      ]}
                    />
                  </Box>
                  <p>{t("pay.look")}</p>
                </>
              ) : null}
            </>
          ),
        };
      case "WAIVED":
        return {
          title: t(when === "over" ? "pay.waived" : `pay.waived.${at}`),
          mark: <Done />,
          body: (
            <>
              <p>{t("pay.waived.body", said)}</p>
              <p>{t("pay.waived.between", said)}</p>
              {when === "now" ? (
                <Go to={href(at === "shop" ? "collect" : "rider")} look="main">
                  {t(at === "shop" ? "parcel.howToCollect" : "parcel.out.see")}
                </Go>
              ) : null}
            </>
          ),
        };
    }
  },
});
