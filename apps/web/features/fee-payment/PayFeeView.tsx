"use client";

import "../../lib/i18n/money";

import {
  BankOutlined,
  CheckCircleFilled,
  EditOutlined,
  ExclamationCircleFilled,
  MobileOutlined,
  QuestionCircleOutlined,
  WalletOutlined,
} from "@ant-design/icons";
import { Button, Input, Radio, Skeleton } from "antd";
import { useEffect, useId, useRef } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { CallSupport } from "../../components/CallSupport";
import { Choice } from "../../components/Choice";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StateMessage } from "../../components/StateMessage";
import { StepBack } from "../../components/StepHeader";
import { useArrival } from "../../components/useArrival";
import { WriteProblem } from "../../components/WriteProblem";
import { phoneInField } from "../../lib/format/phone";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./FeePayment.module.css";
import { lineItems } from "./model";
import { PaymentResult } from "./PaymentResult";
import type { FeePaymentPort, Method, MethodKind, Offer } from "./port";
import { BankToType, MobileToType, titleOf } from "./ToType";
import type { PayFeeWorkflow } from "./usePayFee";

type Workflow = PayFeeWorkflow & { offer: Offer };

const icons = { mpesa: MobileOutlined, airtel: MobileOutlined, bank: BankOutlined } as const;

function Paying({ offer }: { offer: Offer }) {
  const messages = useLanguage();
  const { t } = messages;
  return (
    <Section title={t("pay.paying")}>
      <DetailList
        amounts
        items={[
          ...lineItems(offer.lines, messages),
          { label: t("pay.total"), value: formatMoney(offer.total), isTotal: true },
        ]}
      />
    </Section>
  );
}

/** What has changed since this person last looked, before anything can be sent. */
function News({ workflow }: { workflow: Workflow }) {
  const { offer, amountBefore, trouble } = workflow;
  const { t } = useLanguage();
  if (amountBefore) {
    return (
      <Notice
        tone="attention"
        Icon={EditOutlined}
        title={t("pay.changed.title", {
          before: formatMoney(amountBefore),
          now: formatMoney(offer.total),
        })}
        body={t("pay.changed.body")}
      />
    );
  }
  switch (trouble?.kind) {
    case undefined:
    case "badPhone":
      return null;
    case "outOfDate":
      return (
        <Notice
          tone="attention"
          Icon={EditOutlined}
          title={t("pay.outOfDate.title")}
          body={t("pay.outOfDate.body")}
        />
      );
    case "unknown":
      return (
        <Notice
          tone="unknown"
          Icon={QuestionCircleOutlined}
          title={t("pay.startUnknown.title")}
          body={t("pay.startUnknown.body")}
        />
      );
    default:
      return trouble ? <WriteProblem problem={trouble} /> : null;
  }
}

function Chooser({ workflow }: { workflow: Workflow }) {
  const { offer, offered, chosen, choose, next, online, isStale } = workflow;
  const { t } = useLanguage();
  const labelId = useId();
  const canPay = chosen !== null && !isStale;
  return (
    <div className={styles.main}>
      <p id={labelId} className={styles.strong}>
        {t("pay.how")}
      </p>
      <Radio.Group
        className={styles.stack ?? ""}
        aria-labelledby={labelId}
        value={chosen}
        onChange={(event) => choose(event.target.value as MethodKind)}
      >
        {offered.map(({ method, isTooMuch }) => {
          const { kind, most } = method;
          const Icon = icons[kind];
          return (
            <Radio
              key={kind}
              value={kind}
              disabled={isTooMuch || !online}
              className={`${styles.option} ${kind === chosen ? styles.chosen : ""}`}
            >
              <span className={styles.optionLine}>
                <Icon aria-hidden className={styles.optionIcon ?? ""} />
                <span className={styles.optionWords}>
                  <span className={styles.strong}>{t(`pay.method.${kind}`)}</span>
                  <span>
                    {isTooMuch && most
                      ? t("pay.method.tooMuch", { most: formatMoney(most) })
                      : t(`pay.method.${kind}.hint`)}
                  </span>
                </span>
              </span>
            </Radio>
          );
        })}
      </Radio.Group>
      {chosen === null ? (
        <>
          <p>{t("pay.tooMuchForAll", { total: formatMoney(offer.total) })}</p>
          <div>
            <CallSupport />
          </div>
        </>
      ) : null}
      {canPay ? (
        <div className={styles.actions}>
          <Button type="primary" disabled={!online} onClick={next}>
            {t("pay.next")}
          </Button>
        </div>
      ) : isStale ? (
        <p>{t("pay.refreshFirst")}</p>
      ) : null}
    </div>
  );
}

function Prompt({ workflow, kind }: { workflow: Workflow; kind: Exclude<MethodKind, "bank"> }) {
  const { phone, setPhone, isPhoneBad, corrections, isBusy, isUnknown, online, start } = workflow;
  const { t } = useLanguage();
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (isPhoneBad) form.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [isPhoneBad, corrections]);
  const provider = t(`pay.provider.${kind}`);
  return (
    <form
      ref={form}
      noValidate
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        start(kind, "prompt");
      }}
    >
      <Field
        label={t("pay.phone")}
        hint={t("pay.phone.hint", { provider })}
        problem={isPhoneBad ? t("pay.phone.bad") : null}
      >
        {(control) => (
          <Input
            {...control}
            type="tel"
            autoComplete="tel"
            maxLength={32}
            disabled={isBusy || isUnknown}
            value={phoneInField(phone)}
            onChange={(event) => setPhone(event.target.value)}
          />
        )}
      </Field>
      <div className={styles.actions}>
        <Button type="primary" htmlType="submit" loading={isBusy} disabled={!online}>
          {t(isUnknown ? "pay.checkAgain" : "pay.sendPrompt")}
        </Button>
      </div>
    </form>
  );
}

function Typed({ workflow, method }: { workflow: Workflow; method: Method }) {
  const { offer, start, isBusy, isUnknown, online } = workflow;
  const { t } = useLanguage();
  const { total } = offer;
  return (
    <>
      {method.kind === "bank" ? (
        <>
          <Notice
            tone="attention"
            Icon={ExclamationCircleFilled}
            title={t("pay.bank.quote.title")}
            body={t("pay.bank.quote.body")}
          />
          <BankToType account={method.account} amount={total} />
        </>
      ) : method.payTo ? (
        <MobileToType kind={method.kind} payTo={method.payTo} amount={total} />
      ) : null}
      <p>{t("pay.typed.once")}</p>
      <div className={styles.actions}>
        <Button
          type="primary"
          loading={isBusy}
          disabled={!online}
          onClick={() => start(method.kind, "typed")}
        >
          {t(isUnknown ? "pay.checkAgain" : "pay.typed.done")}
        </Button>
      </div>
    </>
  );
}

function MethodPage({ workflow, method }: { workflow: Workflow; method: Method }) {
  const { offer, way, setWay, back, isBusy, isUnknown, online } = workflow;
  const { t } = useLanguage();
  const heading = useArrival();
  const { kind } = method;
  const canChoose = method.kind !== "bank" && method.takesPrompt && method.payTo !== null;
  return (
    <>
      <div>
        {/* Leaving while nobody knows if it began would invite a second payment. */}
        {isUnknown || isBusy ? null : <StepBack label={t("pay.back")} onClick={back} />}
        <PageHeader headingRef={heading} title={t(titleOf(kind))} />
      </div>
      <News workflow={workflow} />
      {online ? null : <OfflineNote>{t("pay.offline")}</OfflineNote>}
      <div className={styles.columns}>
        <div className={styles.main}>
          {canChoose ? (
            <Choice
              label={t("pay.way", { provider: t(`pay.provider.${kind}`) })}
              value={way}
              isDisabled={isBusy || isUnknown}
              options={[
                { value: "prompt", label: t("pay.way.prompt") },
                { value: "typed", label: t("pay.way.typed") },
              ]}
              onChange={setWay}
            />
          ) : null}
          {kind !== "bank" && way === "prompt" ? (
            <Prompt workflow={workflow} kind={kind} />
          ) : (
            <Typed workflow={workflow} method={method} />
          )}
        </div>
        <div className={styles.aside}>
          {kind === "bank" ? (
            <Section title={t("pay.bank.howLong")}>
              <DetailList
                items={[
                  { label: "PesaLink", value: t("pay.bank.pesalink") },
                  { label: t("pay.bank.transfer"), value: t("pay.bank.nextDay") },
                ]}
              />
            </Section>
          ) : null}
          <Paying offer={offer} />
        </div>
      </div>
    </>
  );
}

export function PayFeeView(workflow: PayFeeWorkflow & { port: FeePaymentPort }) {
  const { state, reload, offer, open, payment, online, staleAfter, port, payAgain } = workflow;
  const { t } = useLanguage();
  const back = { href: pages.money.path, label: t("nav.money") };
  if (payment) {
    return (
      <PaymentResult
        key={payment.id}
        port={port}
        initial={payment}
        online={online}
        onPayAgain={payAgain}
      />
    );
  }
  if (state.kind === "failed") {
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t("pay.error.title")}
          body={t("pay.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  if (!offer) {
    return (
      <>
        <PageHeader
          back={back}
          title={t("pay.title")}
          detail={<p role="status">{t("pay.loading")}</p>}
        />
        <div aria-hidden>
          <Skeleton active={false} paragraph={{ rows: 5 }} />
        </div>
      </>
    );
  }
  if (offer.total.minor <= 0) {
    return (
      <StateMessage
        Icon={CheckCircleFilled}
        title={t("pay.nothingDue.title")}
        actions={
          <ButtonLink type="primary" href={pages.money.path}>
            {t("pay.toMoney")}
          </ButtonLink>
        }
      >
        <p>{t("pay.nothingDue.body")}</p>
        <AsOf at={offer.asOf} />
      </StateMessage>
    );
  }
  if (workflow.offered.length === 0) {
    return (
      <StateMessage
        Icon={WalletOutlined}
        title={t("pay.noWay.title")}
        actions={
          <>
            <CallSupport />
            <ButtonLink href={pages.money.path}>{t("pay.toMoney")}</ButtonLink>
          </>
        }
      >
        <p>{t("pay.noWay.body")}</p>
      </StateMessage>
    );
  }
  const ready = { ...workflow, offer };
  if (open) return <MethodPage key={open.kind} workflow={ready} method={open} />;
  return (
    <>
      <PageHeader
        back={back}
        title={t("pay.title")}
        detail={<AsOf at={offer.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />}
      />
      <News workflow={ready} />
      {online ? null : <OfflineNote>{t("pay.offline")}</OfflineNote>}
      <div className={styles.columns}>
        <Chooser workflow={ready} />
        <div className={styles.aside}>
          <Paying offer={offer} />
        </div>
      </div>
    </>
  );
}
