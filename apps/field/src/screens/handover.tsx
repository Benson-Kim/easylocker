import { type ReactNode, useState } from "react";

import { useText } from "../i18n/translate";
import { Button, Card, Facts, Notice, Pair, Points, Row, useIsTight, Words } from "../ui/basics";
import { BigFact, DigitPad, Result, Say, sayIn, Screen } from "../ui/field";
import { CallSupport, Quote, useWhen } from "../ui/parts";
import { color } from "../theme/tokens";
import type { PayToSeller } from "../work/ports";

/** The parcel and its person, as far as this phone knows them. */
export interface Delivery {
  readonly person: string | null;
  readonly place: string | null;
  readonly directions: string | null;
  readonly number: string | null;
}

const STEPS = 5;
export const firstName = (person: string | null) => person?.split(" ")[0] ?? null;
export const ending = (number: string | null) => number?.slice(-5) ?? "?????";

function useNames(delivery: Delivery) {
  const { t } = useText();
  return {
    first: firstName(delivery.person) ?? t("door.theBuyer"),
    full: delivery.person ?? t("door.nameOnLabel"),
  };
}

export function AtDoor(props: {
  readonly delivery: Delivery;
  readonly arrivedAtMs: number;
  /** What the record can say about where this is. */
  readonly where: string;
  readonly pay: PayToSeller | null;
  readonly isPaid: boolean;
  /** This very parcel was in front of the camera a moment ago. */
  readonly isScanned: boolean;
  readonly onScan: () => void;
  readonly onNotThere: () => unknown;
  readonly onSomeoneElse: () => void;
  readonly onNobody: () => void;
  readonly onNotSafe: () => unknown;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const { delivery, pay } = props;
  const { first, full } = useNames(delivery);
  const mustPay = pay !== null && !props.isPaid;
  const step = t("door.step", { n: 1, of: STEPS });
  return (
    <Screen
      title={t("door.title")}
      step={`${step}. ${t("arrivedAt", { time: times.clock(props.arrivedAtMs) })}`}
      onBack={props.onBack}
      footer={
        <>
          {props.isScanned ? (
            <Button icon="right" label={t("door.isHere", { name: first })} onPress={props.onScan} />
          ) : (
            <Button icon="scan" label={t("door.scan")} onPress={props.onScan} />
          )}
          <Pair>
            <Button kind="second" label={t("door.nobody")} onPress={props.onNobody} />
            <Button
              kind="danger"
              icon="danger"
              label={t("door.notSafe")}
              onPress={props.onNotSafe}
            />
          </Pair>
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("door.askFor", { name: full })}
      </Words>
      <Card>
        {delivery.place !== null && <Words kind="strong">{delivery.place}</Words>}
        {delivery.directions !== null && <Words>{delivery.directions}</Words>}
        <Words>{t("door.parcelEnding", { ending: ending(delivery.number) })}</Words>
        <Words tint={color.textSecondary}>{props.where}</Words>
      </Card>
      {pay === null && delivery.person !== null && (
        <Notice tone="done" icon="right" title={t("door.nothingToPay")} />
      )}
      {pay === null && delivery.person === null && (
        <Notice tone="neutral" icon="info" title={t("door.payUnknown")}>
          {t("door.payUnknown.line")}
        </Notice>
      )}
      {pay !== null && !props.isPaid && (
        <Notice tone="attention" icon="wallet" title={t("door.payFirst")}>
          {t("door.payFirst.line", { amount: pay.amount })}
        </Notice>
      )}
      {pay !== null && props.isPaid && (
        <Notice tone="done" icon="right" title={t("pay.answered")} />
      )}
      <Say
        to="customer"
        words={
          mustPay
            ? sayIn("door.say.pay", { name: full })
            : sayIn(delivery.person === null ? "door.say.noName" : "door.say", { name: full })
        }
      />
      <Button
        kind="link"
        label={t("door.someoneElse", { name: first })}
        onPress={props.onSomeoneElse}
      />
      <Button kind="link" label={t("here.undo")} onPress={props.onNotThere} />
    </Screen>
  );
}

/** Digits first and then the code. They are checked together, and nobody is told which was wrong. */
export function TypeProof(props: {
  readonly step: "DIGITS" | "CODE";
  readonly purpose: "DELIVER" | "COLLECT" | "RETURN";
  readonly start?: string;
  readonly isChecking?: boolean;
  readonly triesLeft: number | null;
  readonly wasWrong?: boolean;
  readonly number: string | null;
  readonly onDone: (typed: string) => unknown;
  readonly onNoCode: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [typed, setTyped] = useState(props.start ?? "");
  const [isSpoken, setSpoken] = useState(false);
  const { step, purpose, triesLeft, wasWrong = false, isChecking = false } = props;
  const isDelivery = purpose === "DELIVER";
  const length = step === "DIGITS" ? 4 : 6;
  const n = isDelivery ? (step === "DIGITS" ? 3 : 4) : 3;
  const place = t("door.step", { n, of: isDelivery ? STEPS : 4 });
  const how = isSpoken ? t("pad.theySay") : t(isDelivery ? "pad.holdPhone" : "pad.turnToSeller");
  const isLast = triesLeft === 1;
  const isTight = useIsTight();
  const others = (
    <Pair>
      <Button
        kind="link"
        label={t(isSpoken ? "pad.theyType" : "pad.iType")}
        onPress={() => setSpoken(!isSpoken)}
      />
      <Button
        kind="link"
        label={t(isDelivery ? "pad.noCode" : "pad.sellerNoCode")}
        onPress={props.onNoCode}
      />
    </Pair>
  );
  const isWrongCode = wasWrong && !isDelivery;
  const warning = isLast
    ? { title: t("pad.lastTry"), line: t("pad.lastTry.line") }
    : isWrongCode
      ? {
          title:
            triesLeft === null ? t("collect.wrong") : t("collect.wrong.tries", { n: triesLeft }),
          line: t("collect.wrong.line", { ending: ending(props.number) }),
        }
      : null;
  const what =
    step === "DIGITS"
      ? "pad.digits"
      : isDelivery
        ? "pad.code"
        : purpose === "COLLECT"
          ? "pad.collectCode"
          : "pad.returnCode";
  return (
    <Screen
      title={t(isDelivery ? "door.title" : "collect.title")}
      step={place}
      onBack={isChecking ? null : props.onBack}
      pad={
        <DigitPad
          length={length}
          value={typed}
          onChange={setTyped}
          isChecking={isChecking}
          isBad={wasWrong && typed === ""}
          how={how}
        />
      }
      footer={
        <>
          <Button
            label={t(step === "DIGITS" ? "next" : "pad.check")}
            isDisabled={typed.length < length || isChecking}
            onPress={async () => {
              await props.onDone(typed);
              if (step === "CODE") setTyped("");
            }}
          />
          {!isTight && others}
        </>
      }
    >
      <Words kind={isTight ? "title" : "heading"} isHeading isCentred most={1.4}>
        {t(what)}
      </Words>
      {warning !== null && (
        <Notice
          tone={isLast ? "attention" : "failed"}
          icon={isLast ? "attention" : "wrong"}
          title={warning.title}
          isAnnounced
        >
          {isTight ? undefined : warning.line}
        </Notice>
      )}
      {isTight && warning !== null && <Words>{warning.line}</Words>}
      {isTight && others}
      {isSpoken && (
        <Notice tone="neutral" icon="info" title={t("pad.quietly")}>
          {t("pad.quietly.line")}
        </Notice>
      )}
    </Screen>
  );
}

export function NotMatched(props: {
  readonly triesLeft: number | null;
  readonly onAgain: () => void;
  readonly onNoCode: () => void;
}) {
  const { t, count } = useText();
  return (
    <Screen
      title={t("door.title")}
      footer={
        <>
          <Button label={t("again")} onPress={props.onAgain} />
          <Button kind="second" icon="question" label={t("pad.noCode")} onPress={props.onNoCode} />
        </>
      }
    >
      <Result tone="failed" icon="wrong" title={t("match.no")} line={t("match.startAgain")} />
      {props.triesLeft !== null && (
        <Words kind="strong">{count("match.tries", props.triesLeft)}</Words>
      )}
      <Say to="customer" words={sayIn("match.say")} />
      <Words>{t("match.which")}</Words>
    </Screen>
  );
}

export type Obstacle =
  | { readonly kind: "LOCKED" }
  | { readonly kind: "EXPIRED" }
  | { readonly kind: "NOT_YET"; readonly fromMs: number | null }
  | { readonly kind: "USED"; readonly atMs: number | null }
  | { readonly kind: "NO_CHECK"; readonly isOnline: boolean }
  | { readonly kind: "NOT_SAVED"; readonly isFull: boolean }
  | { readonly kind: "NOT_ACTIVE" }
  | { readonly kind: "FEE"; readonly reference: string | null }
  | { readonly kind: "ENDED"; readonly takeTo: string; readonly atMs: number };

/** Why the parcel may not change hands now. Each one says who keeps it, what to say and one step. */
export function Keep(props: {
  readonly obstacle: Obstacle;
  readonly purpose: "DELIVER" | "COLLECT";
  readonly onAgain: () => unknown;
  readonly onGoOn: () => void;
  readonly onResend?: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const { obstacle, purpose, onAgain, onGoOn } = props;
  const isDelivery = purpose === "DELIVER";
  const goOn = t(isDelivery ? "keep.goOn" : "keep.leaveWithSeller");
  const again = <Button icon="again" label={t("again")} onPress={onAgain} />;
  const leave = <Button kind="second" label={goOn} onPress={onGoOn} />;
  const frame = (footer: ReactNode, body: ReactNode) => (
    <Screen title={t(isDelivery ? "door.title" : "collect.title")} footer={footer}>
      {body}
    </Screen>
  );
  const to = isDelivery ? "customer" : "seller";
  switch (obstacle.kind) {
    case "LOCKED":
      return frame(
        <>
          <CallSupport kind="main" />
          {leave}
        </>,
        <>
          <Result
            tone="failed"
            icon="lock"
            title={t("keep.locked")}
            line={t(isDelivery ? "keep.locked.line" : "collect.locked.line")}
          />
          <Say to={to} words={sayIn(isDelivery ? "keep.locked.say" : "collect.locked.say")} />
          <Words>{t("keep.locked.wait")}</Words>
        </>,
      );
    case "EXPIRED":
      return frame(
        <>
          <Button label={t("keep.typeNew")} onPress={onAgain} />
          {props.onResend && isDelivery ? (
            <Button
              kind="second"
              icon="message"
              label={t("code.resend")}
              onPress={props.onResend}
            />
          ) : (
            leave
          )}
        </>,
        <>
          <Result
            tone="attention"
            icon="hourglass"
            title={t("keep.expired")}
            line={t(isDelivery ? "keep.expired.line" : "collect.expired.line")}
          />
          <Say to={to} words={sayIn(isDelivery ? "keep.expired.say" : "collect.expired.say")} />
        </>,
      );
    case "NOT_YET":
      return frame(
        <>
          <CallSupport kind="main" />
          {leave}
        </>,
        <Result
          tone="attention"
          icon="hourglass"
          title={t("keep.notYet")}
          line={
            obstacle.fromMs === null
              ? t("keep.notYet.line")
              : t("keep.notYet.from", { time: when(obstacle.fromMs) })
          }
        />,
      );
    case "USED":
      return frame(
        <>
          <CallSupport kind="main" />
          {leave}
        </>,
        <>
          <Result
            tone="failed"
            icon="wrong"
            title={t("keep.used")}
            line={
              obstacle.atMs === null ? null : t("keep.used.here", { time: when(obstacle.atMs) })
            }
          />
          <Words>{t(isDelivery ? "keep.used.line" : "collect.used.line")}</Words>
        </>,
      );
    case "NO_CHECK":
      return frame(
        <>
          {again}
          {leave}
          <CallSupport kind="link" />
        </>,
        <>
          <Result
            tone="unknown"
            icon="question"
            title={t("keep.noCheck")}
            line={t(obstacle.isOnline ? "keep.noCheck.online" : "keep.noCheck.line")}
          />
          <Say to={to} words={sayIn(isDelivery ? "keep.noCheck.say" : "collect.noCheck.say")} />
          {isDelivery && (
            <Notice tone="attention" icon="danger" title={t("keep.stayHere")}>
              {t("keep.stayHere.line")}
            </Notice>
          )}
        </>,
      );
    case "NOT_SAVED":
      return frame(
        <>
          {again}
          <CallSupport />
        </>,
        <>
          <Result
            tone="failed"
            icon="storage"
            title={t(isDelivery ? "keep.notSaved" : "collect.notSaved")}
            line={t(obstacle.isFull ? "keep.notSaved.full" : "keep.notSaved.line")}
          />
          <Words>{t(isDelivery ? "keep.notSaved.yours" : "collect.notSaved.theirs")}</Words>
          <Card>
            <Points
              isNumbered
              items={
                obstacle.isFull
                  ? [t("keep.notSaved.1"), t("keep.notSaved.2")]
                  : [t("keep.notSaved.2")]
              }
            />
          </Card>
        </>,
      );
    case "NOT_ACTIVE":
      return frame(
        <>
          <CallSupport kind="main" />
          {leave}
        </>,
        <Result
          tone="failed"
          icon="stop"
          title={t("keep.notActive")}
          line={t("keep.notActive.line")}
        />,
      );
    case "FEE":
      return frame(
        <>
          {again}
          {leave}
          <CallSupport kind="link" />
        </>,
        <>
          <Result
            tone="attention"
            icon="wallet"
            title={t(isDelivery ? "keep.fee" : "collect.fee")}
            line={t("keep.fee.line")}
          />
          <Say to={to} words={sayIn(isDelivery ? "keep.fee.say" : "collect.fee.say")} />
          <Quote reference={obstacle.reference} />
        </>,
      );
    case "ENDED":
      return frame(
        <Button label={t("nextJob")} onPress={onGoOn} />,
        <>
          <Result
            tone="failed"
            icon="turnBack"
            title={t("keep.ended")}
            line={t("keep.ended.line", { time: when(obstacle.atMs) })}
          />
          <Say to={to} words={sayIn("keep.ended.say")} />
          <Card>
            <Facts rows={[[t("takeItTo"), obstacle.takeTo]]} />
          </Card>
        </>,
      );
  }
}

/** The code was right. The parcel still has to move, and only the rider can say that it did. */
export function GiveIt(props: {
  readonly delivery: Delivery;
  readonly atMs: number;
  readonly isSent: boolean;
  readonly onGave: () => unknown;
  readonly onStillHere: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const { first } = useNames(props.delivery);
  return (
    <Screen
      title={t("door.title")}
      step={t("door.step", { n: 5, of: STEPS })}
      footer={
        <>
          <Button icon="tick" label={t("give.has", { name: first })} onPress={props.onGave} />
          <Button
            kind="second"
            icon="box"
            label={t("give.stillHere")}
            onPress={props.onStillHere}
          />
        </>
      }
    >
      <Result
        tone={props.isSent ? "done" : "attention"}
        icon={props.isSent ? "right" : "upload"}
        title={t("give.now", { name: first })}
        line={t("give.codeRight", { time: when(props.atMs) })}
        isSaved={props.isSent ? "SENT" : "WAITING"}
      />
      <BigFact label={t("scan.ending")} value={ending(props.delivery.number)} />
      <Words>{t("give.wait", { name: first })}</Words>
    </Screen>
  );
}

/** Shown before anything else when the app was closed between the code and the giving. */
export function WasItGiven(props: {
  readonly delivery: Delivery;
  readonly atMs: number;
  readonly onGave: () => unknown;
  readonly onStillHere: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const { first, full } = useNames(props.delivery);
  return (
    <Screen
      title={t("break.title")}
      step={t("break.at", { time: when(props.atMs) })}
      footer={
        <>
          <Button icon="tick" label={t("break.yes", { name: first })} onPress={props.onGave} />
          <Button kind="second" icon="box" label={t("break.no")} onPress={props.onStillHere} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("break.question", { name: first })}
      </Words>
      <Card>
        <Words kind="heading">{ending(props.delivery.number)}</Words>
        <Words>{t("break.for", { name: full })}</Words>
        <Words>{t("give.codeRight", { time: when(props.atMs) })}</Words>
      </Card>
      <Notice tone="neutral" icon="info" title={t("break.notSure")}>
        {t("break.look", { ending: ending(props.delivery.number) })}
      </Notice>
    </Screen>
  );
}

export function StillWithMe(props: {
  readonly delivery: Delivery;
  readonly codeAtMs: number;
  readonly saidAtMs: number;
  readonly onGave: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { first } = useNames(props.delivery);
  return (
    <Screen
      title={t("door.title")}
      step={t("still.used", { time: when(props.codeAtMs) })}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="tick" label={t("still.nowHas", { name: first })} onPress={props.onGave} />
          <CallSupport />
        </>
      }
    >
      <Result
        tone="attention"
        icon="box"
        title={t("still.title")}
        line={t("still.line", { ending: ending(props.delivery.number) })}
      />
      <Card title={t("stop.do")}>
        <Points isNumbered items={[t("still.1", { name: first }), t("still.2"), t("still.3")]} />
      </Card>
      <Notice tone="attention" icon="device" title={t("still.onlyHere")}>
        {t("still.onlyHere.line", { time: when(props.saidAtMs) })}
      </Notice>
    </Screen>
  );
}

export function Given(props: {
  readonly delivery: Delivery;
  readonly takenAtMs: number;
  readonly gaveAtMs: number;
  readonly isSent: boolean;
  readonly onNext: () => void;
  /** Shown while the parcel can still be taken back on record. */
  readonly onProblem?: () => void;
  readonly children?: ReactNode;
}) {
  const { t } = useText();
  const when = useWhen();
  const { delivery, isSent } = props;
  return (
    <Screen
      title={t("door.title")}
      footer={
        <>
          <Button label={t("nextJob")} onPress={props.onNext} />
          {props.onProblem && (
            <Button kind="second" label={t("after.wrong")} onPress={props.onProblem} />
          )}
        </>
      }
    >
      <Result
        tone={isSent ? "done" : "attention"}
        icon={isSent ? "right" : "upload"}
        title={t("given.title")}
        line={when(props.gaveAtMs)}
        isSaved={isSent ? "SENT" : "WAITING"}
      />
      <Card>
        <Facts
          rows={[
            [t("parcel.number"), ending(delivery.number)],
            delivery.person === null ? null : [t("given.for"), delivery.person],
            [
              t("given.held"),
              t("given.fromTo", { from: when(props.takenAtMs), to: when(props.gaveAtMs) }),
            ],
          ]}
        />
      </Card>
      {props.children}
      <Words>{t(isSent ? "given.done" : "given.proof")}</Words>
    </Screen>
  );
}

export function SomeoneElse(props: {
  readonly delivery: Delivery;
  readonly onHasCode: () => void;
  /** Null while the server gives no number that hides both sides. Support calls instead. */
  readonly onCall: (() => unknown) | null;
  readonly onCallSupport: () => unknown;
  readonly onNotHere: () => void;
  readonly onDied: () => void;
  readonly onKeep: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { first } = useNames(props.delivery);
  return (
    <Screen
      title={t("door.title")}
      onBack={props.onBack}
      footer={
        <>
          {props.onCall === null ? (
            <CallSupport kind="main" />
          ) : (
            <Button icon="phone" label={t("call.name", { name: first })} onPress={props.onCall} />
          )}
          <Button kind="second" label={t("else.keep")} onPress={props.onKeep} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("else.who")}
      </Words>
      <Row
        title={t("else.sent", { name: first })}
        line={t("else.sent.line")}
        onPress={props.onHasCode}
      />
      <Row
        title={t("else.noCode")}
        line={t(props.onCall === null ? "else.noCode.support" : "else.noCode.line", {
          name: first,
        })}
        onPress={props.onCall ?? props.onCallSupport}
      />
      <Row
        title={t("else.notHere", { name: first })}
        line={t("else.notHere.line")}
        onPress={props.onNotHere}
      />
      <Row title={t("else.died")} line={t("else.died.line")} onPress={props.onDied} />
      <Notice tone="attention" icon="danger" title={t("else.appOnly")}>
        {t("else.appOnly.line", { name: first })}
      </Notice>
      <Say
        to="customer"
        words={sayIn(props.onCall === null ? "else.say.support" : "else.say", { name: first })}
      />
    </Screen>
  );
}

export function PersonDied(props: { readonly onKeep: () => void; readonly onBack: () => void }) {
  const { t } = useText();
  return (
    <Screen
      title={t("door.title")}
      onBack={props.onBack}
      footer={
        <>
          <CallSupport kind="main" />
          <Button kind="second" label={t("else.keep")} onPress={props.onKeep} />
        </>
      }
    >
      <Say to="customer" words={sayIn("died.say")} />
      <Words>{t("died.line")}</Words>
    </Screen>
  );
}

export type ResendState = "READY" | "SENT" | "NOT_AVAILABLE" | "NO_NETWORK" | "UNKNOWN";

export function NoCode(props: {
  readonly state: ResendState;
  readonly onResend: () => unknown;
  readonly onHasIt: () => void;
  readonly onBack: () => void;
  /** At a counter the next customer is served meanwhile. */
  readonly onHold?: () => unknown;
}) {
  const { t } = useText();
  const { state } = props;
  return (
    <Screen
      title={t("door.title")}
      onBack={props.onBack}
      footer={
        <>
          {state === "READY" || state === "NO_NETWORK" || state === "UNKNOWN" ? (
            <Button icon="message" label={t("code.resend")} onPress={props.onResend} />
          ) : (
            <Button label={t("keep.typeNew")} onPress={props.onHasIt} />
          )}
          <CallSupport />
          {props.onHold && (
            <Button kind="link" icon="pause" label={t("out.hold")} onPress={props.onHold} />
          )}
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("noCode.title")}
      </Words>
      <Card>
        <Points isNumbered items={[t("noCode.1"), t("noCode.2"), t("noCode.3")]} />
      </Card>
      {state === "SENT" && <Notice tone="done" icon="right" title={t("noCode.sent")} isAnnounced />}
      {state === "NOT_AVAILABLE" && (
        <Notice tone="neutral" icon="info" title={t("fetch.notAvailable")} isAnnounced>
          {t("noCode.notAvailable")}
        </Notice>
      )}
      {state === "NO_NETWORK" && (
        <Notice tone="attention" icon="offline" title={t("fetch.noNetwork")} isAnnounced>
          {t("noCode.noNetwork")}
        </Notice>
      )}
      {state === "UNKNOWN" && (
        <Notice tone="unknown" icon="question" title={t("noCode.unknown")} isAnnounced />
      )}
      <Notice tone="attention" icon="attention" title={t("noCode.never")}>
        {t("noCode.never.line")}
      </Notice>
    </Screen>
  );
}
