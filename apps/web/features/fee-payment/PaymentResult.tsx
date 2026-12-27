"use client";

import {
  ExclamationCircleFilled,
  PrinterOutlined,
  ReloadOutlined,
  StopOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { useMemo, useRef, useState } from "react";

import { Announcement } from "../../components/Announcement";
import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { CallSupport } from "../../components/CallSupport";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { useArrival } from "../../components/useArrival";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./FeePayment.module.css";
import { phaseOf, resultFacts, resultWords } from "./model";
import type { FeePayment, FeePaymentPort } from "./port";
import { BankToType, MobileToType, titleOf } from "./ToType";
import { useFeePayment } from "./useFeePayment";

export interface PaymentResultProps {
  port: Pick<FeePaymentPort, "read">;
  initial: FeePayment;
  online: boolean;
  onPayAgain: () => void;
  startsAsking?: boolean;
}

/** Typing our number while a prompt is still out can take the money twice, so it is asked first. */
function InsteadOfPrompt({ startsAsking, onType }: { startsAsking: boolean; onType: () => void }) {
  const { t } = useLanguage();
  const [isAsking, setIsAsking] = useState(startsAsking);
  const opener = useRef<HTMLButtonElement>(null);
  const stay = useRef<HTMLButtonElement>(null);
  return (
    <>
      <Button ref={opener} data-instead onClick={() => setIsAsking(true)}>
        {t("pay.instead.open")}
      </Button>
      <ResponsiveDialog
        open={isAsking}
        title={t("pay.instead.title")}
        safeAction={stay}
        onClose={() => setIsAsking(false)}
        onClosed={() => opener.current?.focus()}
      >
        <p className={styles.strong}>{t("pay.instead.twice")}</p>
        <p>{t("pay.instead.first")}</p>
        <div className={styles.stack}>
          <Button ref={stay} type="primary" onClick={() => setIsAsking(false)}>
            {t("pay.instead.stay")}
          </Button>
          <Button onClick={onType}>{t("pay.instead.go")}</Button>
        </div>
      </ResponsiveDialog>
    </>
  );
}

export function PaymentResult(props: PaymentResultProps) {
  const { port, initial, online, onPayAgain, startsAsking = false } = props;
  const { payment, look, lookNow } = useFeePayment(port, initial, online);
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const now = useNow();
  const heading = useArrival();
  const [isTyping, setIsTyping] = useState(false);
  const moment = useMemo(() => ({ now, format }), [now, format]);
  const phase = phaseOf(payment.status);
  const words = resultWords(payment, messages);
  const { method, way, payTo, account, reference, amount } = payment;
  const isUnsettled = phase === "waiting" || phase === "checking";
  const toMoney = (isMain: boolean) => (
    <ButtonLink {...(isMain ? { type: "primary" } : {})} href={pages.money.path}>
      {t("pay.toMoney")}
    </ButtonLink>
  );
  const said = {
    idle: "",
    looking: "",
    looked: isUnsettled ? t("pay.looked", { time: format.time(payment.asOf) }) : "",
    failed: t("pay.lookFailed"),
  }[look];
  const mayType = phase === "waiting" && way === "prompt" && payTo !== null && method !== "bank";
  return (
    <>
      {/* A change that comes by itself is said, and leaves the focus where it is. */}
      <Announcement>{[words.title, words.strong].filter(Boolean).join(". ")}</Announcement>
      <PageHeader
        back={{ href: pages.money.path, label: t("nav.money") }}
        headingRef={heading}
        title={t(titleOf(method))}
      />
      {online ? null : <OfflineNote>{t("pay.result.offline")}</OfflineNote>}
      <div className={styles.columns}>
        <div className={styles.main}>
          <section
            className={`${styles.card} ${phase === "checking" ? styles.unknown : ""}`}
            {...(phase === "paid" ? { "data-print": "a4" } : {})}
          >
            <div className={styles.top}>
              <StatusTag domain="payment" code={payment.status} />
              <AsOf at={payment.asOf} />
            </div>
            <h2 className={styles.title}>{words.title}</h2>
            {words.strong ? <p className={styles.strong}>{words.strong}</p> : null}
            {words.paragraphs.map((text) => (
              <p key={text}>{text}</p>
            ))}
            <DetailList items={resultFacts(payment, moment, messages)} />
          </section>
          {isTyping ? (
            <Notice
              tone="attention"
              Icon={StopOutlined}
              title={t("pay.instead.first")}
              body={t("pay.instead.twice")}
            />
          ) : null}
          <div className={styles.actions}>
            {isUnsettled ? (
              <Button
                type="primary"
                icon={<ReloadOutlined aria-hidden />}
                loading={look === "looking"}
                disabled={!online}
                onClick={lookNow}
              >
                {t(phase === "checking" ? "pay.checkAgain" : "pay.checkNow")}
              </Button>
            ) : null}
            {mayType && !isTyping ? (
              <InsteadOfPrompt startsAsking={startsAsking} onType={() => setIsTyping(true)} />
            ) : null}
            {phase === "checking" ? <CallSupport /> : null}
            {phase === "paid" ? (
              <>
                {toMoney(true)}
                <Button icon={<PrinterOutlined aria-hidden />} onClick={() => window.print()}>
                  {t("pay.saveReceipt")}
                </Button>
              </>
            ) : null}
            {phase === "failed" || phase === "cancelled" || phase === "expired" ? (
              <>
                {way === "typed" ? toMoney(true) : null}
                <Button
                  {...(way === "prompt" ? { type: "primary" } : {})}
                  disabled={!online}
                  onClick={onPayAgain}
                >
                  {t("pay.payAgain")}
                </Button>
                {way === "typed" ? <CallSupport /> : toMoney(false)}
              </>
            ) : null}
            {phase === "returned" ? toMoney(true) : null}
          </div>
          {said ? (
            <p role="status" className={look === "failed" ? styles.warning : styles.quiet}>
              {look === "failed" ? <ExclamationCircleFilled aria-hidden /> : null}
              <span>{said}</span>
            </p>
          ) : null}
        </div>
        <div className={styles.aside}>
          {isUnsettled && account ? <BankToType account={account} amount={amount} /> : null}
          {phase === "waiting" && payTo && method !== "bank" && (way === "typed" || isTyping) ? (
            <MobileToType kind={method} payTo={payTo} amount={amount} />
          ) : null}
          {phase === "waiting" && way === "prompt" && !isTyping ? (
            <Section title={t("pay.nothing.title")}>
              <p>{t("pay.nothing.body")}</p>
            </Section>
          ) : null}
          {phase === "checking" ? (
            <Section title={t("pay.taken.title")}>
              <p>{t("pay.taken.body", { reference })}</p>
            </Section>
          ) : null}
        </div>
      </div>
    </>
  );
}
