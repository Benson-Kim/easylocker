import { type ReactNode, useState } from "react";

import { useText } from "../i18n/translate";
import { Button, Card, Notice, Points, Row, Tag, Words } from "../ui/basics";
import { AsOf, CountCard, Field, Screen } from "../ui/field";
import { AsOfTime, CallSupport, Fetched, inGroups, Quote, useWhen } from "../ui/parts";
import { Shell } from "../ui/shell";
import type { Answer } from "../work/answer";
import { type Custody, isBack } from "../work/parcelBook";
import type { EarlyReason } from "../work/visits";
import { earlyWords } from "./waiting";
import type { Job, Shift, Work } from "../work/ports";
import { type Delivery, ending } from "./handover";
import { Blocked } from "./jobs";

/** A parcel on the rider's list, with what this phone knows about where it goes. */
export interface Held {
  readonly custody: Custody;
  readonly delivery: Delivery;
  readonly size: string | null;
  readonly dueAtMs: number | null;
  readonly paysSeller: boolean;
  /** Kept on this phone only: the rider went before the wait was over. */
  readonly leftEarly?: EarlyReason;
}

export interface TodayProps {
  readonly name: string;
  readonly worksFor: string | null;
  readonly held: readonly Held[] | null;
  readonly unconfirmed: number;
  readonly refused: readonly Held[];
  /** What the server knows better than this phone. */
  readonly changes?: ReactNode;
  readonly openVisit: Delivery | null;
  readonly notSentInList: number;
  readonly work: Answer<Work> | null;
  /** The trips of the day, when they are planned. */
  readonly trips?: ReactNode;
  /** The stop to show as the next one. Left out without trips: then it is the first job. */
  readonly nextJobId?: string | null | undefined;
  readonly shift: Answer<Shift> | null;
  readonly isOnline: boolean;
  readonly isStale: boolean;
  /** Our side has paused this phone: it still records, and checks no code. */
  readonly isPaused: boolean;
  readonly askStillWorking: boolean;
  readonly onScan: () => void;
  readonly onHolding: () => void;
  readonly onRefused: (held: Held) => void;
  readonly onJob: (job: Job) => void;
  readonly onJobs: () => void;
  readonly onVisit: () => void;
  readonly onShift: () => void;
  readonly onSend: () => unknown;
  readonly onRetry: () => unknown;
}

export function Today(props: TodayProps) {
  const { t } = useText();
  const { now } = Shell.use();
  const when = useWhen();
  const { held, work, shift, refused } = props;
  const isOff = shift?.state === "OK" && shift.value.state === "OFF";
  const late = held?.filter(({ dueAtMs }) => dueAtMs !== null && dueAtMs < now()) ?? [];
  return (
    <Screen
      title={props.name}
      step={props.worksFor}
      tab="today"
      footer={
        isOff ? (
          <Button icon="play" label={t("shift.start")} onPress={props.onShift} />
        ) : (
          <Button icon="scan" label={t("scan.parcel")} onPress={props.onScan} />
        )
      }
    >
      <Words kind="heading" isHeading>
        {t("tab.today")}
      </Words>
      {props.openVisit !== null && (
        <Row
          isStrong
          icon="pin"
          title={t("today.visit")}
          line={t("today.visit.line", { ending: ending(props.openVisit.number) })}
          onPress={props.onVisit}
        />
      )}
      {props.changes}
      {refused.map((item) => (
        <Notice key={item.custody.parcelId} tone="failed" icon="wrong" title={t("today.refused")}>
          <>
            <Words>{t("today.refused.line", { ending: ending(item.delivery.number) })}</Words>
            <Button kind="second" label={t("today.seeWhy")} onPress={() => props.onRefused(item)} />
          </>
        </Notice>
      ))}
      {late.map(({ custody, delivery, dueAtMs }) => (
        <Notice key={custody.parcelId} tone="attention" icon="attention" title={t("today.late")}>
          {t("today.late.line", { ending: ending(delivery.number), time: when(dueAtMs ?? 0) })}
        </Notice>
      ))}
      {props.askStillWorking && (
        <Row
          icon="shift"
          title={t("still.working")}
          line={t("still.working.line")}
          onPress={props.onShift}
        />
      )}
      {props.isPaused && (
        <Notice tone="failed" icon="pause" title={t("today.paused")}>
          <>
            <Words>{t("today.paused.line")}</Words>
            <CallSupport />
          </>
        </Notice>
      )}
      {props.isStale && (
        <Notice tone="attention" icon="attention" title={t("today.old")}>
          <>
            <Words>{t("today.old.line")}</Words>
            <Button kind="second" icon="sync" label={t("records.send")} onPress={props.onSend} />
          </>
        </Notice>
      )}
      {props.trips}
      {held === null ? (
        <Notice tone="neutral" icon="sync" title={t("today.reading")} />
      ) : (
        <CountCard
          count={held.length}
          title={t("today.withYou")}
          line={heldLine(props, t)}
          onPress={props.onHolding}
        />
      )}
      {!props.isOnline && (
        <Notice tone="attention" icon="offline" title={t("today.offline")}>
          {t("today.offline.line")}
        </Notice>
      )}
      <Fetched answer={work} missing={t("jobs.missing")} onRetry={props.onRetry}>
        {({ jobs, blocked }) => {
          const { nextJobId } = props;
          const next = nextJobId === undefined ? jobs[0] : jobs.find(({ id }) => id === nextJobId);
          const more = jobs.filter((job) => job !== next);
          return (
            <>
              {blocked !== null && <Blocked paper={blocked.paper} since={when(blocked.sinceMs)} />}
              {next === undefined && jobs.length > 0 ? null : next === undefined ? (
                <Notice tone="neutral" icon="info" title={t("jobs.none")}>
                  {t("jobs.none.line")}
                </Notice>
              ) : (
                <Card title={t("today.next")}>
                  <Words kind="strong">
                    {t(next.kind === "COLLECT" ? "job.collectFrom" : "job.deliverTo", {
                      name: next.person,
                    })}
                  </Words>
                  <Words>
                    {[next.place.name, next.place.directions].filter(Boolean).join(". ")}
                  </Words>
                  {next.byMs !== null && <Words>{t("job.by", { time: when(next.byMs) })}</Words>}
                  <Button kind="second" label={t("today.open")} onPress={() => props.onJob(next)} />
                </Card>
              )}
              {more.length > 0 && (
                <Row
                  icon="list"
                  title={t("today.more", { n: more.length })}
                  onPress={props.onJobs}
                />
              )}
              {work?.state === "OK" && <AsOfTime atMs={work.asOfMs} />}
            </>
          );
        }}
      </Fetched>
    </Screen>
  );
}

function heldLine(props: TodayProps, t: ReturnType<typeof useText>["t"]): string {
  const { held, unconfirmed, notSentInList } = props;
  if (unconfirmed > 0) return t("today.unconfirmed", { n: unconfirmed });
  if (held?.length === 0) return t("today.nothing");
  return notSentInList > 0 ? t("today.notSent", { n: notSentInList }) : t("today.recorded");
}

export function Holding(props: {
  readonly mustStay?: ReadonlySet<string>;
  readonly held: readonly Held[];
  readonly unconfirmed: readonly Held[];
  readonly isOnline: boolean;
  readonly onOpen: (held: Held) => void;
  readonly onRefused: (held: Held) => void;
  readonly onStillHere: (held: Held) => void;
  readonly onScan: () => void;
  readonly onMissing: () => void;
  readonly onHandIn: () => void;
  readonly onTake: () => void;
}) {
  const { t, count } = useText();
  const when = useWhen();
  const { held, unconfirmed } = props;
  const take = <Row icon="scan" title={t("riders.takeFrom")} onPress={props.onTake} />;
  if (held.length + unconfirmed.length === 0) {
    return (
      <Screen
        title={t("tab.holding")}
        tab="holding"
        footer={<Button icon="scan" label={t("scan.parcel")} onPress={props.onScan} />}
      >
        <Words kind="heading" isHeading>
          {t("hold.none")}
        </Words>
        <Notice tone="done" icon="right" title={t("hold.none.line")} />
        {take}
      </Screen>
    );
  }
  return (
    <Screen
      title={t("tab.holding")}
      tab="holding"
      footer={<Button icon="scan" label={t("scan.parcel")} onPress={props.onScan} />}
    >
      <Words kind="heading" isHeading>
        {count("hold.count", held.length)}
      </Words>
      <AsOf words={t("hold.source")} />
      <Words>{t("hold.answer")}</Words>
      {held.length > 0 && (
        <Row icon="shop" title={t("pass.title.RIDER")} onPress={props.onHandIn} />
      )}
      {take}
      {unconfirmed.length > 0 && (
        <Card title={t("hold.unconfirmed")}>
          {unconfirmed.map(({ custody, delivery }) => (
            <Card key={custody.parcelId}>
              <Words kind="strong">{numberOf(delivery, t)}</Words>
              <Words>{t("hold.gaveAt", { time: when(custody.release?.atMs ?? 0) })}</Words>
              <Words>{t("hold.until")}</Words>
              <Tag tone="unknown" icon="question" label={t("record.unconfirmed")} />
            </Card>
          ))}
          <Words>{t("hold.unconfirmed.line")}</Words>
        </Card>
      )}
      {held.map((item) => (
        <HeldRow
          key={item.custody.parcelId}
          item={item}
          mustStay={props.mustStay?.has(item.custody.parcelId) ?? false}
          onOpen={props.onOpen}
          onRefused={props.onRefused}
          onStillHere={props.onStillHere}
        />
      ))}
      {held.length > 0 && (
        <Button kind="link" label={t("missing.title")} onPress={props.onMissing} />
      )}
    </Screen>
  );
}

const numberOf = (delivery: Delivery, t: ReturnType<typeof useText>["t"]) =>
  delivery.number === null ? t("parcel.unknownNumber") : inGroups(delivery.number);

function HeldRow(props: {
  readonly item: Held;
  readonly mustStay: boolean;
  readonly onOpen: (held: Held) => void;
  readonly onRefused: (held: Held) => void;
  readonly onStillHere: (held: Held) => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { item } = props;
  const { custody, delivery, size, dueAtMs, paysSeller } = item;
  const isRefused = custody.release?.recordState === "REFUSED";
  const isStillHere = custody.release !== null && !isRefused;
  const to = [delivery.person, delivery.place].filter(Boolean).join(", ");
  const open = isRefused ? props.onRefused : isStillHere ? props.onStillHere : props.onOpen;
  return (
    <Row
      title={numberOf(delivery, t)}
      line={to === "" ? null : t("hold.to", { to })}
      onPress={() => open(item)}
    >
      <Words>
        {[size, t("hold.withYou", { time: when(custody.takenAtMs) })].filter(Boolean).join(". ")}
      </Words>
      {props.mustStay && <Tag tone="attention" icon="stop" label={t("stays.tag")} />}
      {isBack(custody) && <Tag tone="attention" icon="turnBack" label={t("hold.back")} />}
      {isRefused && <Tag tone="failed" icon="wrong" label={t("record.refused")} />}
      {isStillHere && <Tag tone="attention" icon="box" label={t("hold.codeUsed")} />}
      {custody.takeState === "WAITING" && (
        <Tag tone="attention" icon="upload" label={t("record.waiting")} />
      )}
      {custody.takeState === "REFUSED" && (
        <Tag tone="failed" icon="wrong" label={t("record.refused")} />
      )}
      {paysSeller && <Tag tone="attention" icon="wallet" label={t("hold.pays")} />}
      {dueAtMs !== null && (
        <Tag tone="attention" icon="hourglass" label={t("hold.due", { time: when(dueAtMs) })} />
      )}
      {custody.lastTry !== null && (
        <Words>{t("hold.tried", { time: when(custody.lastTry.atMs) })}</Words>
      )}
      {item.leftEarly && (
        <Tag
          tone="attention"
          icon="device"
          label={t("early.onList", { why: t(earlyWords[item.leftEarly]) })}
        />
      )}
    </Row>
  );
}

export type MissingState =
  | { readonly kind: "ASK" }
  | { readonly kind: "NOT_AVAILABLE" }
  | { readonly kind: "TOLD"; readonly reference: string }
  | { readonly kind: "NO_ANSWER" };

export function MissingParcel(props: {
  readonly held: readonly Held[];
  readonly state: MissingState;
  readonly onTell: (held: Held, lastSeen: string) => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [chosen, setChosen] = useState<string | null>(null);
  const [lastSeen, setLastSeen] = useState("");
  const { state } = props;
  const parcel = props.held.find(({ custody }) => custody.parcelId === chosen);
  if (state.kind === "TOLD") {
    return (
      <Screen
        title={t("missing.title")}
        footer={<Button label={t("missing.back")} onPress={props.onBack} />}
      >
        <Notice tone="attention" icon="flag" title={t("missing.told")} isAnnounced>
          {t("missing.told.line")}
        </Notice>
        <Quote reference={state.reference} />
      </Screen>
    );
  }
  return (
    <Screen
      title={t("missing.title")}
      onBack={props.onBack}
      footer={
        <>
          {state.kind !== "NOT_AVAILABLE" && (
            <Button
              label={t("missing.tell")}
              isDisabled={parcel === undefined}
              onPress={() => parcel && props.onTell(parcel, lastSeen)}
            />
          )}
          <CallSupport kind={state.kind === "NOT_AVAILABLE" ? "main" : "second"} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("missing.which")}
      </Words>
      {state.kind === "NOT_AVAILABLE" && (
        <Notice tone="attention" icon="info" title={t("missing.call")} isAnnounced>
          {t("missing.call.line")}
        </Notice>
      )}
      {state.kind === "NO_ANSWER" && (
        <Notice tone="unknown" icon="question" title={t("tell.unknown")} isAnnounced />
      )}
      {props.held.map(({ custody, delivery }) => (
        <Button
          key={custody.parcelId}
          kind="second"
          {...(chosen === custody.parcelId ? { icon: "tick" as const } : {})}
          label={numberOf(delivery, t)}
          onPress={() => setChosen(custody.parcelId)}
        />
      ))}
      <Words>{t("missing.look")}</Words>
      <Field label={t("missing.last")} value={lastSeen} onChange={setLastSeen} isLong />
    </Screen>
  );
}

export function BatteryLow(props: {
  readonly percent: number;
  readonly held: readonly Held[];
  readonly waiting: number;
  readonly isOnline: boolean;
  readonly onSend: () => unknown;
  readonly onWritten: () => void;
}) {
  const { t, count } = useText();
  const { held, waiting } = props;
  return (
    <Screen
      title={t("battery.title", { n: props.percent })}
      footer={
        <>
          {waiting > 0 && (
            <Button icon="sync" label={count("battery.send", waiting)} onPress={props.onSend} />
          )}
          <Button
            kind={waiting > 0 ? "second" : "main"}
            icon="write"
            label={t("battery.written")}
            onPress={props.onWritten}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("battery.before")}
      </Words>
      <Points
        isNumbered
        items={[
          ...(waiting > 0
            ? [count(props.isOnline ? "battery.first" : "battery.first.offline", waiting)]
            : []),
          t(held.length > 0 ? "battery.write" : "battery.nothing"),
        ]}
      />
      {held.map(({ custody, delivery }) => (
        <Card key={custody.parcelId}>
          <Words kind="number">{ending(delivery.number)}</Words>
          <Words>
            {[delivery.person, delivery.place].filter(Boolean).join(", ") || t("battery.readLabel")}
          </Words>
        </Card>
      ))}
      <Notice tone="neutral" icon="info" title={t("battery.stops")}>
        {t("battery.stops.line")}
      </Notice>
    </Screen>
  );
}
