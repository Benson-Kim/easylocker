import { type ReactNode, useState } from "react";

import { type Language, useText } from "../i18n/translate";
import {
  Button,
  Card,
  Check,
  Facts,
  Notice,
  Points,
  Row,
  Segments,
  Tag,
  Words,
} from "../ui/basics";
import { CountCard, Result, Screen } from "../ui/field";
import type { IconName } from "../ui/icons";
import { CallSupport, Fetched, inGroups, useWhen } from "../ui/parts";
import { Shell } from "../ui/shell";
import type { Answer } from "../work/answer";
import type { Notice as Message, Shift } from "../work/ports";
import { ending } from "./handover";
import { type ToldState, WhoKnows } from "./told";
import type { Held } from "./home";

export type MoreItem =
  | "shift"
  | "visits"
  | "record"
  | "whatWeRecord"
  | "settings"
  | "earnings"
  | "vehicle"
  | "papers"
  | "paper";

const items: readonly { item: MoreItem; icon: IconName }[] = [
  { item: "shift", icon: "shift" },
  { item: "visits", icon: "list" },
  { item: "record", icon: "document" },
  { item: "whatWeRecord", icon: "eye" },
  { item: "settings", icon: "settings" },
  { item: "earnings", icon: "wallet" },
  { item: "vehicle", icon: "vehicle" },
  { item: "papers", icon: "papers" },
  { item: "paper", icon: "write" },
];

export function More(props: {
  readonly name: string;
  readonly worksFor: string | null;
  readonly shiftSince: number | null;
  readonly onOpen: (item: MoreItem) => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { shiftSince } = props;
  return (
    <Screen title={props.name} step={props.worksFor} tab="more">
      <Words kind="heading" isHeading>
        {t("tab.more")}
      </Words>
      {items.map(({ item, icon }) => (
        <Row
          key={item}
          icon={icon}
          title={t(`more.${item}`)}
          line={
            item === "shift" && shiftSince !== null
              ? t("shift.started", { time: when(shiftSince) })
              : null
          }
          onPress={() => props.onOpen(item)}
        />
      ))}
    </Screen>
  );
}

/** The rider's own working time as this phone knows it, and the plan if the server sent one. */
export interface WorkTime {
  readonly startedAtMs: number | null;
  readonly breakSinceMs: number | null;
}

export type PositionUse = "ON" | "OFF" | "REFUSED";

export function MyShift(props: {
  readonly time: WorkTime;
  readonly server: Answer<Shift> | null;
  readonly held: number;
  readonly position: PositionUse;
  readonly isLongPastEnd: boolean;
  readonly onStart: () => unknown;
  readonly onBreak: () => unknown;
  readonly onResume: () => unknown;
  readonly onEnd: () => void;
  readonly onHolding: () => void;
  readonly onPosition: () => void;
  readonly onRetry: () => unknown;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const { now } = Shell.use();
  const when = useWhen();
  const [ready, setReady] = useState<readonly string[]>([]);
  const { time, server } = props;
  const plan = server?.state === "OK" ? server.value : null;
  const onlyHere = server?.state === "NOT_AVAILABLE" && (
    <Notice tone="neutral" icon="info" title={t("shift.onlyHere")}>
      {t("shift.onlyHere.line")}
    </Notice>
  );
  if (plan?.state === "ELSEWHERE") {
    return (
      <Screen title={t("shift.title")} onBack={props.onBack} footer={<CallSupport />}>
        <Result
          tone="attention"
          icon="shift"
          title={t("shift.elsewhere")}
          line={
            plan.startedAtMs === null ? null : t("shift.started", { time: when(plan.startedAtMs) })
          }
        />
        <Words>{t("shift.elsewhere.line")}</Words>
      </Screen>
    );
  }
  if (time.startedAtMs === null) {
    const checks = ["battery", "paper", "rain"] as const;
    return (
      <Screen
        title={t("shift.title")}
        onBack={props.onBack}
        footer={<Button icon="play" label={t("shift.start")} onPress={props.onStart} />}
      >
        <Words kind="heading" isHeading>
          {t("shift.ready")}
        </Words>
        {plan !== null && (
          <Card title={t("tab.today")}>
            <Facts
              rows={[
                [t("tab.jobs"), String(plan.jobs)],
                [t("shift.area"), plan.area],
                plan.plannedEndMs === null ? null : [t("shift.planned"), when(plan.plannedEndMs)],
              ]}
            />
          </Card>
        )}
        <Card title={t("shift.first")}>
          {checks.map((name) => (
            <Check
              key={name}
              label={t(`shift.check.${name}`)}
              isOn={ready.includes(name)}
              onChange={(isOn) =>
                setReady(isOn ? [...ready, name] : ready.filter((other) => other !== name))
              }
            />
          ))}
        </Card>
        <Notice tone="neutral" icon="pin" title={t(`shift.position.${props.position}`)}>
          {t(`shift.position.${props.position}.line`)}
        </Notice>
        {props.position !== "ON" && (
          <Button kind="link" label={t("shift.position.change")} onPress={props.onPosition} />
        )}
        {onlyHere}
      </Screen>
    );
  }
  const isBreak = time.breakSinceMs !== null;
  return (
    <Screen
      title={t("shift.title")}
      onBack={props.onBack}
      footer={
        <>
          <Button
            label={t(props.isLongPastEnd ? "shift.stopNow" : "shift.end")}
            onPress={props.onEnd}
          />
          <Button
            kind="second"
            icon={isBreak ? "play" : "cup"}
            label={t(isBreak ? "shift.resume" : "shift.break")}
            onPress={isBreak ? props.onResume : props.onBreak}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t(props.isLongPastEnd ? "still.working" : isBreak ? "shift.onBreak" : "shift.on")}
      </Words>
      <Card>
        <Words kind="number">{times.length(now() - time.startedAtMs)}</Words>
        <Words>{t("shift.started", { time: when(time.startedAtMs) })}</Words>
        {plan !== null && plan.plannedEndMs !== null && (
          <Words>{t("shift.plannedEnd", { time: when(plan.plannedEndMs) })}</Words>
        )}
      </Card>
      <CountCard
        count={props.held}
        title={t("today.withYou")}
        line={t(props.held === 0 ? "today.nothing" : "today.recorded")}
        onPress={props.onHolding}
      />
      {plan !== null && (
        <Card title={t("tab.today")}>
          <Facts
            rows={[
              [t("shift.delivered"), String(plan.delivered)],
              [t("shift.handedIn"), String(plan.handedIn)],
              [t("not.title"), String(plan.notDelivered)],
            ]}
          />
        </Card>
      )}
      <Notice
        tone="neutral"
        icon="pin"
        title={t(isBreak ? "shift.position.BREAK" : `shift.position.${props.position}`)}
      >
        {t(isBreak ? "shift.position.BREAK.line" : `shift.position.${props.position}.line`)}
      </Notice>
      {props.isLongPastEnd && <Words>{t("shift.mayStop")}</Words>}
      {onlyHere}
      {server?.state !== "NOT_AVAILABLE" && server?.state !== "OK" && (
        <Fetched answer={server} missing="" onRetry={props.onRetry}>
          {() => null}
        </Fetched>
      )}
    </Screen>
  );
}

/** Ends only once every parcel has an answer. What is unconfirmed is still the rider's, by name. */
export function EndDay(props: {
  readonly held: readonly Held[];
  readonly unconfirmed: readonly Held[];
  readonly waiting: number;
  readonly onEnd: () => unknown;
  /** What was planned and will not be ridden. */
  readonly trips?: ReactNode;
  readonly onHandIn: () => void;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const when = useWhen();
  const [tonight, setTonight] = useState<ReadonlySet<string>>(new Set());
  const [asked, setAsked] = useState<Held | null>(null);
  const { held, unconfirmed, waiting } = props;
  const answered = held.filter(({ custody }) => tonight.has(custody.parcelId)).length;
  const isReady = answered === held.length;
  if (asked !== null) {
    return (
      <Screen
        title={t("end.title")}
        onBack={() => setAsked(null)}
        footer={
          <>
            <Button
              label={t("night.yes")}
              onPress={() => {
                setTonight(new Set([...tonight, asked.custody.parcelId]));
                setAsked(null);
              }}
            />
            <Button kind="second" label={t("night.no")} onPress={() => setAsked(null)} />
          </>
        }
      >
        <Words kind="heading" isHeading>
          {t("night.title")}
        </Words>
        <Words>{t("door.parcelEnding", { ending: ending(asked.delivery.number) })}</Words>
        <Card title={t("night.means")}>
          <Points icon="dash" items={[t("night.1"), t("night.2"), t("night.3")]} />
        </Card>
      </Screen>
    );
  }
  const total = held.length + unconfirmed.length;
  return (
    <Screen
      title={t("end.title")}
      step={held.length === 0 ? null : t("end.answered", { n: answered, of: held.length })}
      onBack={props.onBack}
      footer={
        <>
          <Button label={t("shift.end")} isDisabled={!isReady} onPress={props.onEnd} />
          {!isReady && <Words>{t("end.opens")}</Words>}
        </>
      }
    >
      <Words kind="heading" isHeading>
        {total === 0 ? t("today.nothing") : count("end.answerFor", total)}
      </Words>
      {waiting > 0 && (
        <Notice tone="attention" icon="upload" title={count("end.waiting", waiting)}>
          {t("end.waiting.line")}
        </Notice>
      )}
      {props.trips}
      {held.map((item) => {
        const { custody, delivery } = item;
        const stays = tonight.has(custody.parcelId);
        return (
          <Card key={custody.parcelId}>
            <Words kind="strong">
              {delivery.number === null ? t("parcel.unknownNumber") : inGroups(delivery.number)}
            </Words>
            <Words>
              {[
                delivery.person,
                custody.lastTry === null
                  ? null
                  : t("hold.tried", { time: when(custody.lastTry.atMs) }),
              ]
                .filter(Boolean)
                .join(". ")}
            </Words>
            {stays ? (
              <Tag tone="done" icon="tick" label={t("end.stays")} />
            ) : (
              <>
                <Button kind="second" label={t("end.handIn")} onPress={props.onHandIn} />
                <Button kind="second" label={t("end.tonight")} onPress={() => setAsked(item)} />
              </>
            )}
          </Card>
        );
      })}
      {unconfirmed.map(({ custody, delivery }) => (
        <Card key={custody.parcelId}>
          <Words kind="strong">
            {delivery.number === null ? t("parcel.unknownNumber") : inGroups(delivery.number)}
          </Words>
          <Words>{t("hold.gaveAt", { time: when(custody.release?.atMs ?? 0) })}</Words>
          <Words>{t("hold.until")}</Words>
          <Tag tone="unknown" icon="question" label={t("record.unconfirmed")} />
          <CallSupport />
        </Card>
      ))}
      {unconfirmed.length > 0 && <Words>{t("end.home")}</Words>}
    </Screen>
  );
}

export function DayEnded(props: {
  readonly workedMs: number;
  readonly atMs: number;
  readonly held: number;
  readonly unconfirmed: number;
  readonly waiting: number;
  readonly onDone: () => void;
}) {
  const { t, count, times } = useText();
  const { waiting } = props;
  const isSent = waiting === 0;
  return (
    <Screen title={t("end.title")} footer={<Button label={t("done")} onPress={props.onDone} />}>
      <Result
        tone={isSent ? "done" : "attention"}
        icon={isSent ? "right" : "upload"}
        title={t("ended.title")}
        line={`${times.clock(props.atMs)}. ${t("ended.worked", { time: times.length(props.workedMs) })}`}
      />
      <Card title={t("ended.where")}>
        <Facts
          rows={[
            [t("ended.withYou"), String(props.held)],
            [t("record.unconfirmed"), String(props.unconfirmed)],
            [t("ended.notSent"), String(waiting)],
          ]}
        />
      </Card>
      {isSent ? (
        <Words>{t("ended.off")}</Words>
      ) : (
        <Notice tone="attention" icon="upload" title={count("end.waiting", waiting)}>
          {t("end.waiting.line")}
        </Notice>
      )}
      <Words>{t("ended.position")}</Words>
    </Screen>
  );
}

export interface Preferences {
  readonly language: Language;
  readonly sound: boolean;
  readonly vibration: boolean;
}

export function Settings(props: {
  readonly preferences: Preferences;
  readonly version: string;
  readonly onChange: (preferences: Preferences) => unknown;
  readonly onWhatWeRecord: () => void;
  readonly onSignOut: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { preferences, onChange } = props;
  return (
    <Screen title={t("more.settings")} onBack={props.onBack} footer={<CallSupport kind="main" />}>
      <Card title={t("settings.language")}>
        <Segments
          value={preferences.language}
          onChange={(language) => onChange({ ...preferences, language })}
          options={[
            { value: "en", label: "English" },
            { value: "sw", label: "Kiswahili" },
          ]}
        />
      </Card>
      <Check
        label={t("settings.sound")}
        isOn={preferences.sound}
        onChange={(sound) => onChange({ ...preferences, sound })}
      />
      <Check
        label={t("settings.vibration")}
        isOn={preferences.vibration}
        onChange={(vibration) => onChange({ ...preferences, vibration })}
      />
      <Card title={t("settings.phone")}>
        <Facts rows={[[t("settings.version"), props.version]]} />
      </Card>
      <Notice tone="attention" icon="lock" title={t("settings.fake")}>
        {t("support.never")}
      </Notice>
      <Button
        kind="second"
        icon="eye"
        label={t("more.whatWeRecord")}
        onPress={props.onWhatWeRecord}
      />
      <Button kind="danger" icon="signOut" label={t("signOut.do")} onPress={props.onSignOut} />
    </Screen>
  );
}

export function SignOut(props: {
  readonly waiting: number;
  readonly held: number;
  readonly onSend: () => unknown;
  readonly onSignOut: () => unknown;
  readonly onStay: () => void;
}) {
  const { t, count } = useText();
  const { waiting, held } = props;
  if (waiting > 0) {
    return (
      <Screen
        title={t("signOut.title")}
        onBack={props.onStay}
        footer={
          <>
            <Button icon="sync" label={t("records.send")} onPress={props.onSend} />
            <Button kind="second" label={t("signOut.stay")} onPress={props.onStay} />
            <CallSupport kind="link" />
          </>
        }
      >
        <Result
          tone="failed"
          icon="stop"
          title={t("signOut.cannot")}
          line={count("signOut.waiting", waiting)}
        />
        <Words>{t("signOut.waiting.line")}</Words>
        <Notice tone="neutral" icon="info" title={t("signOut.taken")}>
          {t("signOut.taken.line")}
        </Notice>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("signOut.title")}
      onBack={props.onStay}
      footer={
        <>
          <Button label={t("signOut.stay")} onPress={props.onStay} />
          <Button
            kind="danger"
            label={t(held > 0 ? "signOut.anyway" : "signOut.do")}
            onPress={props.onSignOut}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {held > 0 ? count("signOut.holding", held) : t("signOut.ask")}
      </Words>
      <Words>{t(held > 0 ? "signOut.holding.line" : "signOut.sent")}</Words>
      <Words>{t("signOut.again")}</Words>
    </Screen>
  );
}

const noticeIcons = {
  MONEY: "wallet",
  PLACE: "pin",
  RECORD: "document",
  PAPER: "papers",
  JOB: "list",
} as const satisfies Record<Message["kind"], IconName>;

export function Notices(props: {
  readonly notices: Answer<readonly Message[]> | null;
  readonly onOpen: (message: Message) => void;
  readonly onRetry: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  return (
    <Screen title={t("notices.title")} onBack={props.onBack}>
      <Fetched answer={props.notices} missing={t("notices.missing")} onRetry={props.onRetry}>
        {(notices) =>
          notices.length === 0 ? (
            <Notice tone="neutral" icon="bell" title={t("notices.none")}>
              {t("notices.none.line")}
            </Notice>
          ) : (
            notices.map((message) => (
              <Row
                key={message.id}
                icon={noticeIcons[message.kind]}
                title={message.title}
                line={message.line}
                isStrong={message.isNew}
                onPress={() => props.onOpen(message)}
              >
                <Words>
                  {[message.isNew ? t("notices.new") : null, when(message.atMs)]
                    .filter(Boolean)
                    .join(". ")}
                </Words>
              </Row>
            ))
          )
        }
      </Fetched>
    </Screen>
  );
}

export type HelpKind = "ACCIDENT" | "ROBBED" | "POLICE" | "WANTS_PARCEL" | "ILL" | "BREAKDOWN";
const helpKinds: readonly { kind: HelpKind; icon: IconName }[] = [
  { kind: "ACCIDENT", icon: "danger" },
  { kind: "ROBBED", icon: "lock" },
  { kind: "POLICE", icon: "forbidden" },
  { kind: "WANTS_PARCEL", icon: "box" },
  { kind: "ILL", icon: "attention" },
  { kind: "BREAKDOWN", icon: "vehicle" },
];

export function Help(props: {
  readonly kind: HelpKind | null;
  /** Null for what nobody is told about by itself. */
  readonly told?: ToldState | null;
  readonly held: readonly Held[];
  readonly kinds?: readonly HelpKind[];
  readonly onKind: (kind: HelpKind) => void;
  readonly on999: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { kind, held, kinds } = props;
  const shown = helpKinds.filter((one) => kinds?.includes(one.kind) ?? true);
  const isDanger = kind === null || kind === "ACCIDENT" || kind === "ROBBED" || kind === "ILL";
  const footer = (
    <>
      {isDanger && (
        <Button kind="danger" icon="phone" label={t("help.999")} onPress={props.on999} />
      )}
      <CallSupport kind={isDanger ? "second" : "main"} />
    </>
  );
  if (kind === null) {
    return (
      <Screen title={t("bar.help")} isHelp onBack={props.onBack} footer={footer}>
        <Words kind="heading" isHeading>
          {t("help.youFirst")}
        </Words>
        {shown.map(({ kind: value, icon }) => (
          <Row
            key={value}
            icon={icon}
            title={t(`help.${value}`)}
            onPress={() => props.onKind(value)}
          />
        ))}
        <Words>{t("help.signal")}</Words>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("bar.help")}
      step={t(`help.${kind}`)}
      isHelp
      onBack={props.onBack}
      footer={footer}
    >
      <Words kind="heading" isHeading>
        {t(`help.${kind}.first`)}
      </Words>
      <WhoKnows told={props.told ?? "NOBODY"} />
      <Card>
        <Points
          isNumbered
          items={[t(`help.${kind}.1`), t(`help.${kind}.2`), t(`help.${kind}.3`)]}
        />
      </Card>
      {held.length > 0 && (
        <Card title={t("help.parcels")}>
          <Points
            icon="box"
            items={held.map(({ delivery }) =>
              delivery.number === null ? t("parcel.unknownNumber") : inGroups(delivery.number),
            )}
          />
        </Card>
      )}
      <Words>{t("help.notToday")}</Words>
    </Screen>
  );
}

export type NoticePage = "WHAT" | "RIGHTS" | "POSITION";

export function WhatWeRecord(props: {
  readonly page: NoticePage;
  readonly isFirstTime: boolean;
  readonly readAtMs: number | null;
  readonly onPage: (page: NoticePage) => void;
  readonly onRead: () => unknown;
  readonly onAskPosition: () => unknown;
  readonly onWithoutPosition: () => unknown;
  readonly onBack: (() => void) | null;
}) {
  const { t } = useText();
  const when = useWhen();
  const { page, isFirstTime, readAtMs } = props;
  const step = isFirstTime ? t("start.step", { n: 3 }) : null;
  const title = t(isFirstTime ? "what.before" : "more.whatWeRecord");
  if (page === "WHAT") {
    const what = ["where", "times", "calls", "parcels"] as const;
    const icons = { where: "pin", times: "clock", calls: "phone", parcels: "swap" } as const;
    return (
      <Screen
        title={title}
        step={step}
        onBack={props.onBack}
        footer={<Button label={t("next")} onPress={() => props.onPage("RIGHTS")} />}
      >
        <Words kind="heading" isHeading>
          {t("what.title")}
        </Words>
        <Words>
          {readAtMs === null ? t("what.once") : t("what.readAt", { time: when(readAtMs) })}
        </Words>
        {what.map((name) => (
          <Notice key={name} tone="neutral" icon={icons[name]} title={t(`what.${name}`)}>
            <>
              <Words>{t(`what.${name}.line`)}</Words>
              <Words kind="strong">{t(`what.${name}.seen`)}</Words>
            </>
          </Notice>
        ))}
        <Words>{t("what.photos")}</Words>
      </Screen>
    );
  }
  if (page === "RIGHTS") {
    return (
      <Screen
        title={title}
        step={step}
        onBack={() => props.onPage("WHAT")}
        footer={
          <>
            <Button icon="tick" label={t("rights.read")} onPress={props.onRead} />
            <CallSupport kind="second" />
          </>
        }
      >
        <Card title={t("rights.not")}>
          <Points icon="dash" items={[t("rights.not.1"), t("rights.not.2"), t("rights.not.3")]} />
        </Card>
        <Card title={t("rights.auto")}>
          <Words>{t("rights.auto.line")}</Words>
        </Card>
        <Card title={t("rights.person")}>
          <Words>{t("rights.person.line")}</Words>
        </Card>
        <Card title={t("rights.can")}>
          <Points items={[t("rights.can.1"), t("rights.can.2")]} />
        </Card>
        <Words>{t("rights.kept")}</Words>
      </Screen>
    );
  }
  return (
    <Screen
      title={title}
      step={step}
      onBack={() => props.onPage("RIGHTS")}
      footer={
        <>
          <Button icon="pin" label={t("position.ask")} onPress={props.onAskPosition} />
          <Button kind="second" label={t("position.without")} onPress={props.onWithoutPosition} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("position.title")}
      </Words>
      <Words>{t("position.line")}</Words>
      <Card title={t("position.yes")}>
        <Points items={[t("position.yes.1"), t("position.yes.2")]} />
      </Card>
      <Card title={t("position.no")}>
        <Points icon="dash" items={[t("position.no.1"), t("position.no.2")]} />
      </Card>
    </Screen>
  );
}
