import type { ReactNode } from "react";

import { definePage, type Shown } from "../page";
import { Actions, AsOf, Box, CallUs, Done, Facts, Go, Lead, Note, Row, Steps, Tag } from "../parts";
import type { SellerPayment } from "../port";
import { paymentLooks } from "../statusTag";
import type { View } from "../view";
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

function Till({ payment, words }: { payment: SellerPayment; words: Words }) {
  const { t, money } = words;
  const { till, amount, tillName, seller } = payment;
  const big = (text: string) => <span className="big">{text}</span>;
  return (
    <Box title={t("pay.till.title")}>
      <Facts
        facts={[
          [t("pay.till"), big(till)],
          [t("pay.amount"), big(money(amount))],
          tillName === null ? null : [t("pay.name"), tillName],
        ]}
      />
      {tillName === null ? (
        <Note tone="attention" icon="warning" title={t("pay.noName")}>
          <p>{t("pay.noName.body", { seller })}</p>
        </Note>
      ) : (
        <p>{t("pay.name.stop")}</p>
      )}
    </Box>
  );
}

function expected(payment: SellerPayment, view: View): ReactNode {
  const { t } = view.words;
  const { at } = payment;
  return (
    <>
      <Lead>{t(`pay.when.${at}`)}</Lead>
      <Till payment={payment} words={view.words} />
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
    </>
  );
}

function claimed(payment: SellerPayment, view: View): Shown {
  const { words, now } = view;
  const { t } = words;
  const { claim, seller, at, amount } = payment;
  const standing = <Standing payment={payment} view={view} />;
  if (claim && now >= claim.waitUntil) {
    return {
      title: t("pay.silent"),
      body: (
        <>
          {standing}
          <Lead>{t(`pay.silent.lead.${at}`)}</Lead>
          <Note tone="neutral" icon="pause" title={t("pay.kept")}>
            <p>{t("pay.kept.body")}</p>
          </Note>
          <p>{t("pay.silent.body", { seller, when: words.moment(claim.supportAsksAt) })}</p>
          <p>{t("pay.keepSms")}</p>
          <CallUs words={words} look="plain" />
        </>
      ),
    };
  }
  return {
    title: t("pay.waiting", { seller }),
    body: (
      <>
        {standing}
        {claim ? (
          <p>
            {t("pay.waiting.body", {
              time: words.recent(claim.at, now),
              amount: words.money(amount),
            })}
          </p>
        ) : null}
        <Note tone="attention" icon="clock" title={t("pay.notAgain")}>
          {claim ? (
            <p>
              {t(now < claim.remindAt ? "pay.notAgain.remind" : "pay.notAgain.reminded", {
                time: words.time(claim.at),
                remind: words.time(claim.remindAt),
              })}
            </p>
          ) : null}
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

export const paymentPage = definePage<SellerPayment>({
  id: "payment",
  needs: "owner",
  load: (port) => port.sellerPayment(),
  offline: ({ asOf }, { words }) => words.runs("pay.offline", { time: words.time(asOf) }),
  failed: { load: ["pay.failed.title", "pay.failed.body"] },
  show: (payment, view) => {
    const { words, href, now } = view;
    const { t, money } = words;
    const { seller, at, amount, till, status, answeredAt, asOf } = payment;
    const time = words.recent(answeredAt ?? asOf, now);
    const said = { seller, time, amount: money(amount) };
    const standing = <Standing payment={payment} view={view} />;
    switch (status) {
      case "EXPECTED":
        return {
          title: t("pay.title", { seller }),
          body: (
            <>
              {standing}
              {expected(payment, view)}
            </>
          ),
        };
      case "CLAIMED_PAID":
        return claimed(payment, view);
      case "CONFIRMED":
        return {
          title: t("pay.confirmed", { seller }),
          mark: <Done />,
          body: (
            <>
              {standing}
              <p>{t(`pay.confirmed.${at}`, said)}</p>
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
          ),
        };
      case "DISPUTED":
        return {
          title: t("pay.disputed", { seller }),
          body: (
            <>
              {standing}
              <p>{t("pay.disputed.body", said)}</p>
              <Box title={t("pay.disputed.do")}>
                <Steps
                  steps={[
                    [t("pay.disputed.1"), t("pay.disputed.1.note", { ...said, till })],
                    [t(`pay.disputed.2.${at}`), t(`pay.disputed.2.${at}.note`)],
                    [t("pay.disputed.3", said), t("pay.disputed.3.note")],
                  ]}
                />
              </Box>
              <Note tone="attention" icon="clock" title={t("pay.disputed.wait")}>
                <p>{t("pay.disputed.wait.body")}</p>
              </Note>
              <Actions>
                <Go to={href("report", { about: "PAYMENT" })} look="main">
                  {t("pay.disputed.report")}
                </Go>
                <CallUs words={words} look="plain" />
              </Actions>
            </>
          ),
        };
      case "WAIVED":
        return {
          title: t(`pay.waived.${at}`),
          mark: <Done />,
          body: (
            <>
              <p>{t("pay.waived.body", said)}</p>
              <p>{t("pay.waived.between", said)}</p>
              <Go to={href(at === "shop" ? "collect" : "rider")} look="main">
                {t(at === "shop" ? "parcel.howToCollect" : "parcel.out.see")}
              </Go>
            </>
          ),
        };
    }
  },
});
