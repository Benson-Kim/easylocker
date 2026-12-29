import { useState } from "react";
import { View } from "react-native";

import { useText } from "../i18n/translate";
import { color, size, space } from "../theme/tokens";
import { Button, Card, Choice, Facts, Icon, Notice, Pair, Points, Row, Words } from "../ui/basics";
import { Field, Result, Screen } from "../ui/field";
import { CallSupport, useWhen } from "../ui/parts";
import {
  type CallResult,
  type EarlyReason,
  mayRecordNobodyAnswered,
  type Visit,
  VISIT_RULES,
} from "../work/visits";
import type { VisitTerms } from "../work/ports";
import { type HowRefused, REFUSAL_WORDS, type RefusalWords } from "../work/refusals";
import { type Delivery, ending, firstName } from "./handover";
import { type ToldState, WhoKnows } from "./told";
import type { RecordState } from "../work/recordState";

/** Counts up. The time it started stands beside it, so it means something after a restart. */
export function WaitClock(props: { readonly waitedMs: number; readonly line: string }) {
  const { t } = useText();
  const seconds = Math.floor(props.waitedMs / 1_000);
  const value = t("wait.clock", {
    m: Math.floor(seconds / 60),
    s: String(seconds % 60).padStart(2, "0"),
  });
  return (
    <Card>
      <View
        accessible
        style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: space.sm }}
      >
        <Icon name="clock" px={size.iconLarge} />
        <View style={{ flexShrink: 1 }}>
          <Words kind="number">{value}</Words>
          <Words>{props.line}</Words>
        </View>
      </View>
    </Card>
  );
}

export type AttemptReason = "NOT_ANSWERING" | "NOT_FOUND" | "REFUSED" | "CLOSED" | "UNSAFE";

export function WhyNot(props: {
  readonly visit: Pick<Visit, "arrivedAtMs"> | null;
  readonly onNobody: () => void;
  readonly onReason: (reason: Exclude<AttemptReason, "NOT_ANSWERING">) => unknown;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const { visit, onReason } = props;
  return (
    <Screen
      title={t("not.title")}
      step={visit === null ? null : t("arrivedAt", { time: times.clock(visit.arrivedAtMs) })}
      onBack={props.onBack}
    >
      <Words kind="heading" isHeading>
        {t("not.what")}
      </Words>
      <Row
        icon="danger"
        title={t("not.unsafe")}
        line={t("not.unsafe.line")}
        onPress={() => onReason("UNSAFE")}
      />
      <Row
        icon="phone"
        title={t("not.nobody")}
        line={t("not.nobody.line")}
        onPress={props.onNobody}
      />
      <Row icon="pin" title={t("not.found")} onPress={() => onReason("NOT_FOUND")} />
      <Row icon="forbidden" title={t("not.refused")} onPress={() => onReason("REFUSED")} />
      <Row
        icon="lock"
        title={t("not.closed")}
        line={t("not.closed.line")}
        onPress={() => onReason("CLOSED")}
      />
    </Screen>
  );
}

const callWords = {
  CONNECTED: "call.connected",
  NO_ANSWER: "call.noAnswer",
  OFF: "call.off",
  DIALLER: "call.dialler",
} as const satisfies Record<CallResult, string>;

function Calls(props: { readonly visit: Visit }) {
  const { t, times } = useText();
  return (
    <Points
      icon="phone"
      items={props.visit.calls.map(
        ({ atMs, result }) => `${times.clock(atMs)} ${t(callWords[result])}`,
      )}
    />
  );
}

export function NobodyAnswers(props: {
  readonly delivery: Delivery;
  readonly visit: Visit;
  readonly waitedMs: number;
  readonly terms?: VisitTerms;
  /** False while the server gives no number that hides both sides. Then no call is asked for. */
  readonly canCall: boolean;
  readonly onCall: () => unknown;
  readonly onRecord: () => void;
  readonly onLeave: () => void;
  readonly onCame: () => void;
  readonly onRefused: () => void;
  readonly onNotSafe: () => unknown;
}) {
  const { t, times } = useText();
  const { visit, waitedMs, canCall, terms = VISIT_RULES } = props;
  const isReady = mayRecordNobodyAnswered(waitedMs, visit.calls, canCall, terms);
  const opensAt = times.clock(visit.arrivedAtMs + terms.waitMs);
  const missing = canCall ? Math.max(0, terms.calls - visit.calls.length) : 0;
  const name = firstName(props.delivery.person) ?? t("door.theBuyer");
  const isOnlyDialler = visit.calls.some(({ result }) => result === "DIALLER");
  return (
    <Screen
      title={t("nobody.title")}
      step={t("arrivedAt", { time: times.clock(visit.arrivedAtMs) })}
      footer={
        <>
          {isReady && <Button label={t("nobody.record")} onPress={props.onRecord} />}
          <Button kind="danger" icon="danger" label={t("wait.notSafe")} onPress={props.onNotSafe} />
          <Pair>
            <Button kind="second" label={t("wait.mustLeave")} onPress={props.onLeave} />
            <Button kind="second" label={t("wait.came")} onPress={props.onCame} />
          </Pair>
        </>
      }
    >
      <WaitClock
        waitedMs={waitedMs}
        line={t(waitedMs >= terms.waitMs ? "wait.enough" : "wait.of", {
          n: Math.ceil(terms.waitMs / 60_000),
          time: times.clock(visit.arrivedAtMs),
        })}
      />
      {canCall && (
        <Card title={t("wait.calls", { n: visit.calls.length, of: terms.calls })}>
          <Calls visit={visit} />
          <Button
            kind="second"
            icon="phone"
            label={t("call.name", { name })}
            onPress={props.onCall}
          />
        </Card>
      )}
      {!isReady && (
        <Words>
          {missing > 0
            ? t("wait.opens.calls", { time: opensAt, n: missing })
            : t("wait.opens", { time: opensAt })}
        </Words>
      )}
      <Button kind="link" label={t("not.refused")} onPress={props.onRefused} />
      {isOnlyDialler && (
        <Notice tone="neutral" icon="info" title={t("wait.dialler")}>
          {t("wait.dialler.line")}
        </Notice>
      )}
      <Words>
        {t(
          canCall
            ? "wait.protects"
            : visit.position === null
              ? "wait.protects.waitOnly"
              : "wait.protects.noCalls",
        )}
      </Words>
      {!canCall && (
        <>
          <Words>{t("wait.noNumber", { name })}</Words>
          <CallSupport kind="link" />
        </>
      )}
    </Screen>
  );
}

type Leaving = "NOT_SAFE" | EarlyReason;

export function LeaveEarly(props: {
  readonly visit: Visit;
  readonly waitedMs: number;
  readonly start?: Leaving;
  readonly problem?: boolean;
  /** The server hears of it. Without this, only the phone knows. */
  readonly isTold?: boolean;
  readonly onLeave: (reason: Leaving) => unknown;
  readonly onStay: () => void;
}) {
  const { t, times } = useText();
  const [reason, setReason] = useState<Leaving | null>(props.start ?? null);
  const { visit } = props;
  return (
    <Screen
      title={t("nobody.title")}
      step={t("arrivedAt", { time: times.clock(visit.arrivedAtMs) })}
      footer={
        <>
          <Button
            label={t("early.save")}
            isDisabled={reason === null}
            onPress={() => reason && props.onLeave(reason)}
          />
          <Button kind="second" label={t("early.stay")} onPress={props.onStay} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("early.title")}
      </Words>
      <Words>{t("early.why")}</Words>
      <Choice
        value={reason}
        onChange={setReason}
        options={[
          { value: "NOT_SAFE", label: t("not.unsafe"), line: t("early.unsafe.line") },
          { value: "RAIN", label: t("early.rain") },
          { value: "LATE", label: t("early.late") },
          { value: "OTHER", label: t("early.other") },
        ]}
      />
      <Card>
        <Points
          icon="dash"
          items={[
            t("arrivedAt", { time: times.clock(visit.arrivedAtMs) }),
            t("early.waited", { n: Math.floor(props.waitedMs / 60_000) }),
          ]}
        />
      </Card>
      {props.problem && (
        <Notice tone="failed" icon="wrong" title={t("store.failed")} isAnnounced>
          {t("store.failed.line")}
        </Notice>
      )}
      <Notice tone="attention" icon="device" title={t("early.recorded")}>
        {t(props.isTold ? "early.recorded.told" : "early.recorded.line")}
      </Notice>
    </Screen>
  );
}

export const earlyWords = {
  RAIN: "early.rain",
  LATE: "early.late",
  OTHER: "early.other",
} as const satisfies Record<EarlyReason, string>;

const reasonWords = {
  NOT_ANSWERING: "reason.nobody",
  NOT_FOUND: "reason.notFound",
  REFUSED: "reason.refused",
  CLOSED: "reason.closed",
  UNSAFE: "reason.unsafe",
} as const satisfies Record<AttemptReason, string>;

export { reasonWords };

/** An earlier server counts a refusal as a try, so nothing else is promised there. */
function countsAs(reason: AttemptReason, isTold: boolean) {
  if (reason === "UNSAFE") return "check.noTry";
  return reason === "REFUSED" && isTold ? "check.refused" : "check.counts";
}

/** Only what is really recorded stands above the line; what stays on the phone stands below it. */
export function CheckAttempt(props: {
  readonly reason: AttemptReason;
  readonly refused?: { readonly said: RefusalWords; readonly how: HowRefused } | undefined;
  /** All of it goes to the server. An earlier one takes only the reason. */
  readonly isTold: boolean;
  readonly visit: Visit | null;
  readonly waitedMs: number;
  readonly problem: "NOT_SAVED" | "FULL" | "STOPPED" | null;
  readonly onSave: () => unknown;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const { visit, problem, refused } = props;
  const distance = visit?.distanceM ?? null;
  return (
    <Screen
      title={t("not.title")}
      step={t("check.step")}
      onBack={props.onBack}
      footer={
        <Button label={t(problem === null ? "check.save" : "again")} onPress={props.onSave} />
      }
    >
      {problem !== null && (
        <Notice
          tone="failed"
          icon="wrong"
          title={t(problem === "FULL" ? "store.full" : "store.failed")}
          isAnnounced
        >
          {t(
            problem === "FULL"
              ? "store.full.line"
              : problem === "STOPPED"
                ? "check.stopped"
                : "store.failed.line",
          )}
        </Notice>
      )}
      <Card title={t("check.sent")}>
        <Facts rows={[[t("check.reason"), t(reasonWords[props.reason])]]} />
        <Words>{t(countsAs(props.reason, props.isTold))}</Words>
      </Card>
      {visit !== null && (
        <Card title={t(props.isTold ? "check.with" : "check.onPhone")}>
          <Facts
            rows={[
              refused === undefined ? null : [t("refuse.what"), t(`refuse.${refused.said}`)],
              refused === undefined ? null : [t("refuse.how"), t(`refuse.how.${refused.how}`)],
              [t("check.arrived"), times.clock(visit.arrivedAtMs)],
              [t("check.waited"), times.length(props.waitedMs)],
              visit.calls.length === 0 ? null : [t("check.calls"), String(visit.calls.length)],
              [
                t("check.position"),
                visit.position === null
                  ? t("check.noPosition")
                  : distance === null
                    ? t("check.hasPosition")
                    : t("here.metres", { n: distance }),
              ],
              [t("check.photo"), t("check.noPhoto")],
            ]}
          />
          {!props.isTold && <Words tint={color.textSecondary}>{t("check.onPhone.line")}</Words>}
        </Card>
      )}
      <Words>{t("check.noChange")}</Words>
    </Screen>
  );
}

export function StillHaveIt(props: {
  readonly delivery: Delivery;
  /** The rider left before the wait was over. Unless `isTold`, only this phone knows it. */
  readonly leftEarly?: EarlyReason | undefined;
  readonly isTold?: boolean;
  readonly answer: RecordState;
  readonly takeTo: { readonly name: string; readonly by: string | null } | null;
  readonly onNext: () => void;
}) {
  const { t } = useText();
  const { takeTo, isTold = false } = props;
  return (
    <Screen title={t("not.title")} footer={<Button label={t("nextJob")} onPress={props.onNext} />}>
      <Result
        tone="attention"
        icon="box"
        title={t("still.title")}
        line={t("door.parcelEnding", { ending: ending(props.delivery.number) })}
        {...(props.leftEarly === undefined || isTold ? { answer: props.answer } : {})}
      />
      {props.leftEarly !== undefined && isTold && (
        <Notice tone="attention" icon="info" title={t("early.told")}>
          {t("early.told.line", { why: t(earlyWords[props.leftEarly]) })}
        </Notice>
      )}
      {props.leftEarly !== undefined && !isTold && (
        <Notice tone="attention" icon="device" title={t("early.kept")}>
          {t("early.kept.line", { why: t(earlyWords[props.leftEarly]) })}
        </Notice>
      )}
      {takeTo === null ? (
        <Notice tone="neutral" icon="info" title={t("takeTo.unknown")}>
          {t("takeTo.unknown.line")}
        </Notice>
      ) : (
        <Card>
          <Facts
            rows={[
              [t("takeItTo"), takeTo.name],
              takeTo.by === null ? null : [t("bringBy"), takeTo.by],
            ]}
          />
        </Card>
      )}
      <Words>{t("still.answer")}</Words>
    </Screen>
  );
}

export function TheyRefuse(props: {
  readonly onNext: (
    refused: { readonly said: RefusalWords; readonly how: HowRefused },
    words: string,
  ) => void;
  readonly onBack: () => void;
  /** Nobody phones a counter to refuse. Only a shop can send its own words. */
  readonly isAtCounter?: boolean;
}) {
  const { t } = useText();
  const [said, setSaid] = useState<RefusalWords | null>(null);
  const [words, setWords] = useState("");
  const [how, setHow] = useState<HowRefused | null>(props.isAtCounter === true ? "MET" : null);
  return (
    <Screen
      title={t("not.refused")}
      onBack={props.onBack}
      footer={
        <Button
          label={t("next")}
          isDisabled={said === null || how === null}
          onPress={() => said && how && props.onNext({ said, how }, words)}
        />
      }
    >
      <Words kind="heading" isHeading>
        {t("refuse.what")}
      </Words>
      <Choice
        value={said}
        onChange={setSaid}
        options={REFUSAL_WORDS.map((value) => ({ value, label: t(`refuse.${value}`) }))}
      />
      {props.isAtCounter === true ? (
        <Field label={t("ownWords")} value={words} onChange={setWords} isLong />
      ) : (
        <>
          <Words kind="heading" isHeading>
            {t("refuse.how")}
          </Words>
          <Choice
            value={how}
            onChange={setHow}
            options={(["MET", "PHONED"] as const).map((value) => ({
              value,
              label: t(`refuse.how.${value}`),
            }))}
          />
        </>
      )}
      <Notice tone="neutral" icon="info" title={t("refuse.after")}>
        {t("refuse.after.line")}
      </Notice>
    </Screen>
  );
}

/** Opens after the record is on the phone. The rider is asked for nothing. */
export function LeaveNow(props: {
  readonly atMs: number;
  readonly isSaved: boolean;
  readonly told: ToldState;
  readonly isRecordSent: boolean;
  readonly onSafe: () => void;
  readonly onSaveAgain: () => unknown;
  readonly onEmergency: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  return (
    <Screen
      title={t("door.notSafe")}
      footer={
        <>
          <Button label={t("unsafe.safe")} onPress={props.onSafe} />
          <Button kind="danger" icon="phone" label={t("help.999")} onPress={props.onEmergency} />
          <CallSupport />
        </>
      }
    >
      <Result tone="failed" icon="danger" title={t("unsafe.leave")} line={t("unsafe.leave.line")} />
      <WhoKnows told={props.told} isRecordSent={props.isRecordSent} />
      {props.isSaved ? (
        <Words>{t("unsafe.saved", { time: when(props.atMs) })}</Words>
      ) : (
        <Notice tone="attention" icon="attention" title={t("unsafe.notSaved")}>
          <>
            <Words>{t("unsafe.notSaved.line")}</Words>
            <Button kind="second" label={t("again")} onPress={props.onSaveAgain} />
          </>
        </Notice>
      )}
      <Words>{t("unsafe.nothing")}</Words>
    </Screen>
  );
}

export function PlacePhoto(props: { readonly onTake: () => unknown; readonly onSkip: () => void }) {
  const { t } = useText();
  return (
    <Screen
      title={t("photo.title")}
      footer={
        <>
          <Button icon="camera" label={t("photo.take")} onPress={props.onTake} />
          <Button kind="second" label={t("photo.broken")} onPress={props.onSkip} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("photo.what")}
      </Words>
      <Points items={[t("photo.look")]} />
      <Points icon="forbidden" items={[t("photo.noPeople")]} />
    </Screen>
  );
}
