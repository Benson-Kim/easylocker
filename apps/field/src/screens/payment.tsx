import { useText } from "../i18n/translate";
import { Button, Card, Notice, Pair, Points, Row, Tag, Words } from "../ui/basics";
import { BigFact, Result, Say, sayIn, Screen } from "../ui/field";
import { CallSupport, useWhen } from "../ui/parts";
import type { PayToSeller } from "../work/ports";
import { VISIT_RULES } from "../work/visits";
import { type Delivery, ending } from "./handover";
import { WaitClock } from "./waiting";
import type { RecordState } from "../work/recordState";

/**
 * With no network no answer can arrive, so the buyer is asked not to pay. No till is shown. The same
 * when the phone asked whom to pay and was not told.
 */
export function DoNotPayYet(props: {
  readonly isUntold?: boolean;
  readonly person: string | null;
  readonly onLook: () => unknown;
  readonly onKeep: () => void;
  readonly onPaidAlready: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { isUntold = false } = props;
  return (
    <Screen
      title={t("pay.title")}
      step={props.person}
      onBack={props.onBack}
      footer={
        <>
          <Button
            icon="again"
            label={t(isUntold ? "pay.askWhom" : "pay.lookAgain")}
            onPress={props.onLook}
          />
          <Button kind="second" label={t("pay.goKeep")} onPress={props.onKeep} />
          <Button kind="link" label={t("pay.already")} onPress={props.onPaidAlready} />
        </>
      }
    >
      <Result
        tone="attention"
        icon={isUntold ? "question" : "offline"}
        title={t("pay.notYet")}
        line={t(isUntold ? "pay.untold.line" : "pay.notYet.line")}
      />
      <Say to="customer" words={sayIn(isUntold ? "pay.untold.say" : "pay.notYet.say")} />
      <Words>{t(isUntold ? "pay.untold.more" : "pay.tillLater")}</Words>
    </Screen>
  );
}

export function ShowTill(props: {
  readonly person: string | null;
  readonly pay: PayToSeller;
  readonly onSaysPaid: () => unknown;
  readonly onNotSame: () => void;
  readonly onWillNot: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { pay } = props;
  return (
    <Screen
      title={t("pay.title")}
      step={t("pay.before")}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="message" label={t("pay.saysPaid")} onPress={props.onSaysPaid} />
          <Pair>
            <Button kind="second" label={t("pay.notSame")} onPress={props.onNotSame} />
            <Button kind="second" label={t("pay.willNot")} onPress={props.onWillNot} />
          </Pair>
        </>
      }
    >
      <BigFact label={t(pay.kind === "TILL" ? "pay.till" : "pay.pochi")} value={pay.number} />
      <BigFact label={t("pay.amount")} value={pay.amount} />
      <BigFact label={t("pay.name")} value={pay.name} />
      <Say
        to="customer"
        words={sayIn(pay.kind === "TILL" ? "pay.say" : "pay.say.pochi", { amount: pay.amount })}
      />
      <Notice tone="attention" icon="attention" title={t("pay.noCash")}>
        {t("pay.noCash.line")}
      </Notice>
    </Screen>
  );
}

export function TillNotSame(props: { readonly onKeep: () => void; readonly onBack: () => void }) {
  const { t } = useText();
  return (
    <Screen
      title={t("pay.title")}
      onBack={props.onBack}
      footer={
        <>
          <CallSupport kind="main" />
          <Button kind="second" label={t("pay.goKeep")} onPress={props.onKeep} />
        </>
      }
    >
      <Result tone="failed" icon="stop" title={t("till.stop")} line={t("till.stop.line")} />
      <Say to="customer" words={sayIn("till.say")} />
    </Screen>
  );
}

export function WaitForSeller(props: {
  readonly saidAtMs: number;
  readonly waitedMs: number;
  /** How long a seller is given. */
  readonly answerMs?: number;
  readonly isOnline: boolean;
  readonly answer: "NONE" | "NOT_SEEN";
  readonly onLeave: () => unknown;
  readonly onCheck: () => unknown;
}) {
  const { t, times } = useText();
  const { waitedMs, isOnline, answer, answerMs = VISIT_RULES.sellerAnswerMs } = props;
  const isLong = waitedMs >= answerMs;
  const leave = (kind: "main" | "second") => (
    <Button kind={kind} label={t(isLong ? "pay.goKeep" : "pay.mustGo")} onPress={props.onLeave} />
  );
  return (
    <Screen
      title={t("pay.title")}
      step={t("pay.keep")}
      footer={
        <>
          {isLong || answer === "NOT_SEEN" ? leave("main") : null}
          <Button kind="second" icon="again" label={t("pay.askAgain")} onPress={props.onCheck} />
          {isLong || answer === "NOT_SEEN" ? null : leave("second")}
          <CallSupport kind="link" />
        </>
      }
    >
      <Tag tone="attention" icon="message" label={t("pay.tag")} />
      <WaitClock waitedMs={waitedMs} line={t("pay.since", { time: times.clock(props.saidAtMs) })} />
      {!isOnline && (
        <Notice tone="attention" icon="offline" title={t("pay.noAnswerHere")}>
          {t("pay.noAnswerHere.line")}
        </Notice>
      )}
      {answer === "NOT_SEEN" ? (
        <>
          <Notice tone="failed" icon="wrong" title={t("pay.notSeen")} isAnnounced />
          <Say to="customer" words={sayIn("pay.notSeen.say")} />
          <Card title={t("pay.often")}>
            <Points icon="dash" items={[t("pay.often.1"), t("pay.often.2"), t("pay.often.3")]} />
          </Card>
        </>
      ) : (
        <>
          <Words kind="heading" isHeading>
            {t(isLong ? "pay.long" : "pay.waiting")}
          </Words>
          <Words>{t(isLong ? "pay.long.line" : "pay.waiting.line")}</Words>
          <Say to="customer" words={sayIn(isLong ? "pay.long.say" : "pay.waiting.say")} />
        </>
      )}
      <Notice tone="neutral" icon="info" title={t("pay.notProof")}>
        {t("pay.notProof.line")}
      </Notice>
    </Screen>
  );
}

/** The check for the code arrives only once the seller confirmed the money or let it go. */
export function SellerAnswered(props: {
  readonly atMs: number;
  readonly how: "CONFIRMED" | "LET_GO" | "ANSWERED";
  /** The parcel was scanned a moment ago and has stayed in the hand. */
  readonly isInHand?: boolean;
  readonly onNext: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const title = {
    CONFIRMED: t("pay.confirmed"),
    LET_GO: t("pay.letGo"),
    ANSWERED: t("pay.answered"),
  }[props.how];
  return (
    <Screen
      title={t("pay.title")}
      footer={
        props.isInHand ? (
          <Button label={t("pay.toDigits")} onPress={props.onNext} />
        ) : (
          <Button icon="scan" label={t("door.scan")} onPress={props.onNext} />
        )
      }
    >
      <Result tone="done" icon="right" title={title} line={when(props.atMs)} />
      <Words>{t(props.isInHand ? "pay.nowDigits" : "pay.nowCode")}</Words>
    </Screen>
  );
}

export function LeftUnpaid(props: {
  readonly delivery: Delivery;
  readonly answer: RecordState;
  readonly onNext: () => void;
}) {
  const { t } = useText();
  return (
    <Screen title={t("pay.title")} footer={<Button label={t("nextJob")} onPress={props.onNext} />}>
      <Result
        tone="attention"
        icon="box"
        title={t("pay.left")}
        line={t("door.parcelEnding", { ending: ending(props.delivery.number) })}
        answer={props.answer}
      />
      <Card title={t("whatNext")}>
        <Points isNumbered items={[t("pay.left.1"), t("pay.left.2")]} />
      </Card>
      <Words>{t("pay.left.line")}</Words>
    </Screen>
  );
}

export function WillNotPay(props: {
  readonly onNoMoney: () => void;
  readonly onRefuses: () => void;
  readonly onThoughtPaid: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  return (
    <Screen title={t("pay.title")} onBack={props.onBack}>
      <Words kind="heading" isHeading>
        {t("willNot.what")}
      </Words>
      <Row
        title={t("willNot.noMoney")}
        line={t("willNot.noMoney.line")}
        onPress={props.onNoMoney}
      />
      <Row
        title={t("willNot.refuses")}
        line={t("willNot.refuses.line")}
        onPress={props.onRefuses}
      />
      <Row
        title={t("willNot.thought")}
        line={t("willNot.thought.line")}
        onPress={props.onThoughtPaid}
      />
      <Words>{t("willNot.stays")}</Words>
    </Screen>
  );
}
