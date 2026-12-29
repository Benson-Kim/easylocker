import { useState } from "react";
import { View } from "react-native";

import type { FieldStatus } from "../offline/statusFeed";
import type { PlainKey } from "../i18n/translate";
import { useText } from "../i18n/translate";
import { space, type Tone } from "../theme/tokens";
import {
  Button,
  Card,
  Choice,
  Facts,
  Notice,
  Points,
  Row,
  Segments,
  Tag,
  Words,
} from "../ui/basics";
import { CountCard, Field, Result, Screen } from "../ui/field";
import type { IconName } from "../ui/icons";
import { AsOfTime, CallSupport, useWhen } from "../ui/parts";
import { Shell } from "../ui/shell";
import type { HandInAnswer } from "../server/handInLeft";
import type { RecordLine } from "../work/parcelBook";
import type { Told } from "../work/ports";
import type { RecordState } from "../work/recordState";
import { ending } from "./handover";
import { PhoneNumberOfDevice } from "./start";

/** A line of the rider's record, with the parcel's number if this phone knows it. */
export interface ShownRecord extends RecordLine {
  readonly number: string | null;
  readonly person: string | null;
  /** Whose press it was, on a phone that several people share. */
  readonly by?: string | null;
}

const kindWords: Readonly<Record<string, PlainKey>> = {
  COLLECT: "kind.COLLECT",
  TRANSFER: "kind.TRANSFER",
  HANDOVER: "kind.HANDOVER",
  RETURN: "kind.RETURN",
  RETURN_HANDOVER: "kind.RETURN_HANDOVER",
  ATTEMPT_FAILED: "kind.ATTEMPT_FAILED",
  RECIPIENT_REFUSED: "kind.RECIPIENT_REFUSED",
  CODE_REJECTED: "kind.CODE_REJECTED",
  PAYMENT_CLAIMED: "kind.PAYMENT_CLAIMED",
  MANUAL: "kind.MANUAL",
};
const kindOf = ({ event }: RecordLine): PlainKey => kindWords[event.kind] ?? "kind.OTHER";

export const stateLooks: Readonly<
  Record<RecordState, { tone: Tone; icon: IconName; label: PlainKey }>
> = {
  WAITING: { tone: "attention", icon: "upload", label: "record.waiting" },
  SENT: { tone: "sent", icon: "tick", label: "record.sent" },
  CONFIRMED: { tone: "done", icon: "right", label: "record.confirmed" },
  UNCONFIRMED: { tone: "unknown", icon: "question", label: "record.unconfirmed" },
  REFUSED: { tone: "failed", icon: "wrong", label: "record.refused" },
};

const HOUR = 3_600_000;
const OLD_MS = 12 * HOUR;

export function Records(props: {
  readonly status: FieldStatus;
  readonly isOnline: boolean;
  readonly waiting: readonly ShownRecord[];
  /** What the server said when it was asked to take what a lost key left behind. */
  readonly handIn?: HandInAnswer | null;
  readonly onSend: () => unknown;
  readonly onRecord: () => void;
  readonly onClock: () => void;
  readonly onBack: () => void;
}) {
  const { t, count, times } = useText();
  const when = useWhen();
  const { status, isOnline } = props;
  const { pendingCount: n, lastSync, oldestUnsyncedAgeMs: age, syncing } = status;
  const outcome = lastSync?.outcome;
  const since =
    lastSync?.outcome === "IN_SYNC"
      ? t("records.last", { time: when(lastSync.atMs) })
      : t("sync.never");
  const isOld = age !== null && age > OLD_MS;
  const clock = status.clockOffsetMs !== null && (
    <Row icon="clock" title={t("clock.title")} line={t("clock.fixFirst")} onPress={props.onClock} />
  );
  const left = status.leftCount > 0 && (
    <>
      <Notice tone="attention" icon="document" title={count("records.left", status.leftCount)}>
        {t(
          props.handIn === "NOT_AVAILABLE"
            ? "records.left.notYet"
            : props.handIn === "REFUSED"
              ? "records.left.refused"
              : "records.left.waits",
        )}
      </Notice>
      {(props.handIn === "NOT_AVAILABLE" || props.handIn === "REFUSED") && <CallSupport />}
    </>
  );
  if (n === 0) {
    const isKnown = outcome === "IN_SYNC";
    return (
      <Screen
        title={t("records.title")}
        onBack={props.onBack}
        footer={
          <Button
            kind="second"
            icon="document"
            label={t("records.mine")}
            onPress={props.onRecord}
          />
        }
      >
        <Result
          tone={isKnown ? "done" : "neutral"}
          icon={isKnown ? "right" : "dash"}
          title={t(isKnown ? "records.all" : "sync.nothing")}
          line={since}
        />
        {left}
        {clock}
      </Screen>
    );
  }
  return (
    <Screen
      title={t("records.title")}
      onBack={props.onBack}
      footer={
        <>
          <Button
            icon="sync"
            label={t("records.send")}
            isDisabled={syncing}
            onPress={props.onSend}
          />
          {(isOld || outcome === "REFUSED") && <CallSupport />}
        </>
      }
    >
      {isOld ? (
        <>
          <Words kind="heading" isHeading>
            {count("records.old", n, { age: times.length(age) })}
          </Words>
          <Words>{t("records.old.line")}</Words>
          <Card title={t("records.try")}>
            <Points
              isNumbered
              items={[t("records.try.1"), t("records.try.2"), t("records.try.3")]}
            />
          </Card>
        </>
      ) : (
        <CountCard count={n} title={t("records.waiting")} line={since} onPress={props.onRecord} />
      )}
      {syncing && (
        <Notice tone="sent" icon="sync" title={count("sync.sending", n)}>
          {t("records.sending")}
        </Notice>
      )}
      {!syncing && !isOnline && (
        <Notice tone="attention" icon="offline" title={t("fetch.noNetwork")}>
          {t("records.byThemselves")}
        </Notice>
      )}
      {!syncing &&
        isOnline &&
        (outcome === "NO_ANSWER" || outcome === "BUSY" || outcome === "NO_PROGRESS") && (
          <Notice tone="attention" icon="attention" title={t("records.noAnswer")} isAnnounced>
            {t("records.byThemselves")}
          </Notice>
        )}
      {!syncing && outcome === "REFUSED" && (
        <Notice tone="failed" icon="wrong" title={t("records.refused")} isAnnounced>
          {t("records.refused.line")}
        </Notice>
      )}
      {!syncing && outcome === "STORAGE_FAILED" && (
        <Notice tone="failed" icon="storage" title={t("sync.unread")} isAnnounced>
          {t("records.storage")}
        </Notice>
      )}
      {left}
      {clock}
      <Card title={t("records.order")}>
        {props.waiting.map((line) => (
          <View key={line.event.sequence} style={{ gap: space.xxs }}>
            <Words>
              {`${times.clock(line.event.occurred_at_ms)}  ${t(kindOf(line))} ${line.number === null ? "" : ending(line.number)}`}
            </Words>
          </View>
        ))}
      </Card>
      <Button kind="link" label={t("records.mine")} onPress={props.onRecord} />
    </Screen>
  );
}

/** The server refuses times that have not come yet, so a clock that is ahead must be put right. */
export function WrongClock(props: {
  readonly offsetMs: number;
  readonly onSettings: () => unknown;
  readonly onGoOn: () => void;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const { now } = Shell.use();
  const { offsetMs } = props;
  const isAhead = offsetMs > 0;
  const shown = (ms: number) => `${times.date(ms)}, ${times.clock(ms)}`;
  return (
    <Screen
      title={t("clock.title")}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="settings" label={t("settings.open")} onPress={props.onSettings} />
          <Button kind="second" label={t("clock.goOn")} onPress={props.onGoOn} />
          <CallSupport kind="link" />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t(isAhead ? "clock.ahead" : "clock.behind", { by: times.length(Math.abs(offsetMs)) })}
      </Words>
      <Card>
        <Facts
          rows={[
            [t("clock.phone"), shown(now())],
            [t("clock.real"), shown(now() - offsetMs)],
          ]}
        />
      </Card>
      <Notice tone="failed" icon="attention" title={t("clock.fixFirst")}>
        {t(isAhead ? "clock.why" : "clock.why.behind")}
      </Notice>
      <Card>
        <Points isNumbered items={[t("clock.1"), t("clock.2"), t("clock.3")]} />
      </Card>
    </Screen>
  );
}

export function Stopped(props: {
  readonly why: "COPY" | "REVOKED" | "DAMAGED";
  readonly deviceId: string;
  readonly unsent: number;
}) {
  const { t, count } = useText();
  const { why, unsent } = props;
  return (
    <Screen title={t("stopped.title")} footer={<CallSupport kind="main" />}>
      <Result tone="failed" icon="stop" title={t("stopped.stop")} line={t(`stopped.${why}`)} />
      <Card title={t("stop.do")}>
        <Points isNumbered items={[t("stop.keep"), t("stop.call"), t("stop.other")]} />
      </Card>
      <PhoneNumberOfDevice deviceId={props.deviceId} />
      {unsent > 0 && <Words kind="strong">{count("stopped.unsent", unsent)}</Words>}
      <Words>{t("stopped.nothing")}</Words>
    </Screen>
  );
}

const NAMES_KEPT_MS = 48 * HOUR;

export function MyRecord(props: {
  readonly lines: readonly ShownRecord[];
  readonly hasOlder: boolean;
  readonly asOfMs: number | null;
  readonly start?: "ALL" | "MINE";
  readonly onOpen: (line: ShownRecord) => void;
  readonly onOlder: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { now } = Shell.use();
  const when = useWhen();
  const [side, setSide] = useState(props.start ?? "ALL");
  const mine = props.lines.filter(({ state }) => state === "REFUSED");
  const shown = side === "ALL" ? props.lines : mine;
  return (
    <Screen title={t("record.title")} onBack={props.onBack}>
      <Segments
        value={side}
        onChange={setSide}
        options={[
          { value: "ALL", label: t("record.all") },
          { value: "MINE", label: t("record.needsMe", { n: mine.length }) },
        ]}
      />
      {props.asOfMs !== null && <AsOfTime atMs={props.asOfMs} />}
      {shown.length === 0 && (
        <Notice
          tone="neutral"
          icon="info"
          title={t(side === "ALL" ? "record.none" : "record.noneMine")}
        >
          {t("record.none.line")}
        </Notice>
      )}
      {shown.map((line) => {
        const { event, state, number, person } = line;
        const look = stateLooks[state];
        const isRecent = now() - event.occurred_at_ms < NAMES_KEPT_MS;
        return (
          <Row
            key={event.sequence}
            title={[t(kindOf(line)), number === null ? null : ending(number)]
              .filter(Boolean)
              .join(" ")}
            line={[when(event.occurred_at_ms), isRecent ? person : null].filter(Boolean).join(". ")}
            onPress={() => props.onOpen(line)}
          >
            <Tag tone={look.tone} icon={look.icon} label={t(look.label)} />
          </Row>
        );
      })}
      {props.hasOlder && <Button kind="second" label={t("record.older")} onPress={props.onOlder} />}
    </Screen>
  );
}

const reasonWords: Readonly<Record<string, PlainKey>> = {
  NOT_HOLDER: "why.NOT_HOLDER",
  GRANT_REUSED: "why.GRANT_REUSED",
  BAD_GRANT: "why.BAD_GRANT",
  BAD_TIME: "why.BAD_TIME",
  REVOKED_DEVICE: "why.REVOKED_DEVICE",
  DEVICE_NOT_ACTIVE: "why.DEVICE_NOT_ACTIVE",
  WRONG_DEVICE: "why.WRONG_DEVICE",
  AFTER_TERMINAL: "why.AFTER_TERMINAL",
  WRONG_STATE: "why.WRONG_STATE",
};

/** The server's codes come in either case. An unknown one is said to be unknown. */
export const reasonKey = (reason: string | null): PlainKey =>
  reasonWords[(reason ?? "").toUpperCase()] ?? "why.OTHER";

export function OneRecord(props: {
  readonly line: ShownRecord;
  readonly onSide: () => void;
  readonly onClock: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { line } = props;
  const { event, state, number } = line;
  const look = stateLooks[state];
  const isRefused = state === "REFUSED";
  return (
    <Screen
      title={t(isRefused ? "record.needs" : "record.title")}
      onBack={props.onBack}
      footer={
        isRefused ? (
          <>
            <Button icon="write" label={t("side.add")} onPress={props.onSide} />
            <CallSupport />
          </>
        ) : undefined
      }
    >
      <Result
        tone={look.tone}
        icon={look.icon}
        title={t(look.label)}
        line={[t(kindOf(line)), number === null ? null : ending(number)].filter(Boolean).join(" ")}
      />
      <Card>
        <Facts
          rows={[
            [t("record.when"), when(event.occurred_at_ms)],
            [t("record.number"), String(event.sequence)],
            line.by ? [t("record.by"), line.by] : null,
          ]}
        />
      </Card>
      {isRefused && (
        <>
          <Card title={t("record.why")}>
            <Words>{t(reasonKey(line.reason))}</Words>
          </Card>
          <Card title={t("record.holder")}>
            <Words>{t("record.holder.line")}</Words>
          </Card>
          {reasonKey(line.reason) === "why.BAD_TIME" && (
            <Button kind="second" icon="clock" label={t("clock.title")} onPress={props.onClock} />
          )}
        </>
      )}
      <Words>{t(`state.${state}`)}</Words>
    </Screen>
  );
}

const told = [
  "GAVE_WITH_CODE",
  "LEFT_AT_SHOP",
  "STILL_HAVE_IT",
  "DO_NOT_KNOW",
] as const satisfies readonly Told[];

export function MySide(props: {
  readonly state: "ASK" | "SENT" | "NOT_AVAILABLE" | "NO_ANSWER";
  readonly onSend: (told: Told, words: string) => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [choice, setChoice] = useState<Told | null>(null);
  const [words, setWords] = useState("");
  const { state } = props;
  if (state === "SENT") {
    return (
      <Screen title={t("side.title")} footer={<Button label={t("done")} onPress={props.onBack} />}>
        <Result tone="done" icon="right" title={t("side.sent")} line={t("side.sent.line")} />
      </Screen>
    );
  }
  const isMissing = state === "NOT_AVAILABLE";
  return (
    <Screen
      title={t("side.title")}
      onBack={props.onBack}
      footer={
        isMissing ? (
          <CallSupport kind="main" />
        ) : (
          <Button
            label={t("side.send")}
            isDisabled={choice === null}
            onPress={() => choice && props.onSend(choice, words)}
          />
        )
      }
    >
      <Words kind="heading" isHeading>
        {t("not.what")}
      </Words>
      {isMissing && (
        <Notice tone="attention" icon="info" title={t("fetch.notAvailable")} isAnnounced>
          {t("side.call")}
        </Notice>
      )}
      {state === "NO_ANSWER" && (
        <Notice tone="unknown" icon="question" title={t("tell.unknown")} isAnnounced />
      )}
      <Choice
        value={choice}
        onChange={setChoice}
        options={told.map((value) => ({ value, label: t(`side.${value}`) }))}
      />
      <Field label={t("ownWords")} value={words} onChange={setWords} isLong />
    </Screen>
  );
}
