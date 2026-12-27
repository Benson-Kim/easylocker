"use client";

import { Button, Input } from "antd";
import { useCallback, useState } from "react";

import { DetailList } from "../../components/DetailList";
import { Field } from "../../components/Field";
import { Section } from "../../components/Section";
import { AgainField } from "../../components/staff/AgainField";
import { BigValue } from "../../components/staff/BigValue";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { OldAndNew } from "../../components/staff/OldAndNew";
import { Options } from "../../components/staff/Options";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isTenfold } from "../../components/staff/tenfold";
import { type Decision, useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { useNow } from "../../lib/clock/ClockProvider";
import { startOfDay } from "../../lib/format/days";
import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasMessage } from "../../lib/i18n/translate";
import { dayWords, History } from "./History";
import {
  changeMark,
  plannedIn,
  settingName,
  settingsHref,
  sizeOf,
  typedValue,
  unitOf,
  valueBefore,
  valueWords,
} from "./model";
import type { PastValue, SettingChange, SettingDetails, SettingsPort } from "./port";
import { UsedTag } from "./UsedTag";
import { WaitingNotice } from "./WaitingNotice";

export interface SettingPageProps {
  port: SettingsPort;
  name: string;
  /** The value for one place, or for everywhere. */
  placeId: string | null;
}

const SWITCH = ["on", "off"] as const;
const STARTS = ["now", "later"] as const;
type Start = (typeof STARTS)[number];

interface Draft {
  text: string;
  start: Start;
  day: string;
}
const LONGEST_REASON = 500;
const empty: Draft = { text: "", start: "now", day: "" };

interface FormProps {
  setting: SettingDetails;
  placeId: string | null;
  draft: Draft;
  onDraft: (change: Partial<Draft>) => void;
  /** An unlikely value typed a second time. */
  again: string;
  onAgain: (again: string) => void;
  note: ReturnType<typeof useNote>;
  decision: Decision<SettingChange>;
}

function ChangeForm(props: FormProps) {
  const { setting, placeId, draft, onDraft, again, onAgain, note, decision } = props;
  const messages = useLanguage();
  const { t, language } = messages;
  const { online } = useStaff();
  const now = useNow();
  const [isAsked, setIsAsked] = useState(false);
  const [reason, setReason] = useState<string | null>(null);
  const { name, kind, least, most, currency, value: before, needsTwo } = setting;
  const words = (value: typeof before) => valueWords(value, setting, messages);

  const planned = plannedIn(setting.history?.items ?? [], now);
  const next = typedValue(setting, draft.text);
  const from = draft.start === "later" ? startOfDay(draft.day, DEFAULT_TIME_ZONE) : null;
  const isStartWrong = draft.start === "later" && (from === null || from <= now);
  const isOwnValue = setting.source === (placeId === null ? "platform" : "location");
  const isSame = next === before && isOwnValue && planned.length === 0;
  const [sizeBefore, sizeNext] = [
    sizeOf(setting, before),
    next === null ? null : sizeOf(setting, next),
  ];
  const isUnlikely = sizeNext !== null && isTenfold(sizeBefore, sizeNext);
  const isRepeated =
    !isUnlikely && kind !== "currency" ? true : typedValue(setting, again) === next;

  const range = {
    least: (least ?? 0).toLocaleString("en-KE"),
    most: (most ?? 0).toLocaleString("en-KE"),
  };
  const impossible =
    kind === "whole_number"
      ? t("staff.number", range)
      : kind === "currency"
        ? t("setting.currency.problem")
        : kind === "switch"
          ? t("setting.choose")
          : t("staff.amount");
  const problem = next === null ? impossible : isSame ? t("setting.same") : null;
  const unit = unitOf(name);
  const label = unit
    ? t(`setting.newValue.unit.${unit}`)
    : kind === "amount" && currency
      ? t("setting.newValue.amount", { currency })
      : t("setting.newValue");
  const still = planned.filter((one) => one.from > (from ?? now));
  const canSend = next !== null && problem === null && !isStartWrong && isRepeated;

  const review = () => {
    setIsAsked(true);
    const isLeftOut = !setting.keepsReason || (!needsTwo && note.value.trim() === "");
    const written = isLeftOut ? null : note.checked();
    if (!canSend || (!isLeftOut && written === null)) return;
    setReason(written);
    decision.open();
  };
  const what =
    next === null
      ? ""
      : from === null
        ? t("setting.save.now", { next: words(next) })
        : t("setting.save.later", {
            date: dayWords(from, language),
            next: words(next),
            before: words(before),
          });
  const agreed =
    next === null
      ? ""
      : from === null
        ? t("setting.ask.now", { next: words(next) })
        : t("setting.ask.later", { date: dayWords(from, language), next: words(next) });

  return (
    <Section title={t("setting.new")}>
      <OldAndNew
        old={{ label: t("settings.now"), value: words(before) }}
        next={{ label: t("setting.new"), value: next === null ? "–" : words(next) }}
      />
      {kind === "switch" ? (
        <Options
          legend={t("setting.newValue")}
          value={SWITCH.find((one) => one === draft.text) ?? null}
          options={SWITCH.map((value) => ({ value, label: t(`setting.${value}`) }))}
          problem={isAsked ? problem : null}
          onChange={(text) => onDraft({ text })}
        />
      ) : (
        <Field
          label={label}
          {...(kind === "whole_number" ? { hint: t("setting.range", range) } : {})}
          problem={isAsked ? problem : null}
        >
          {(control) => (
            <Input
              {...control}
              inputMode={kind === "currency" ? "text" : "decimal"}
              autoComplete="off"
              value={draft.text}
              onChange={(event) => {
                onDraft({ text: event.target.value });
                onAgain("");
              }}
            />
          )}
        </Field>
      )}
      {isUnlikely && next !== null ? (
        <AgainField
          next={words(next)}
          before={words(before)}
          isMore={(sizeNext ?? 0) > (sizeBefore ?? 0)}
          value={again}
          isWrong={isAsked && !isRepeated}
          onChange={onAgain}
        />
      ) : null}
      {kind === "currency" && next !== null && !isSame ? (
        <Field
          label={t("setting.currency.again", { next: String(next) })}
          problem={isAsked && !isRepeated ? t("staff.tenfold.wrong") : null}
        >
          {(control) => (
            <Input
              {...control}
              autoComplete="off"
              value={again}
              onPaste={(event) => event.preventDefault()}
              onChange={(event) => onAgain(event.target.value)}
            />
          )}
        </Field>
      ) : null}
      <Options
        legend={t("setting.start")}
        value={draft.start}
        options={STARTS.map((value) => ({ value, label: t(`setting.start.${value}`) }))}
        onChange={(start) => onDraft({ start })}
      />
      {draft.start === "later" ? (
        <Field
          label={t("setting.start.day")}
          hint={t("setting.start.day.hint")}
          problem={isAsked && isStartWrong ? t("setting.start.day.problem") : null}
        >
          {(control) => (
            <Input
              {...control}
              type="date"
              value={draft.day}
              onChange={(event) => onDraft({ day: event.target.value })}
            />
          )}
        </Field>
      ) : null}
      {setting.keepsReason ? (
        <NoteField
          label={t(needsTwo ? "setting.reason.needed" : "setting.reason.optional")}
          value={note.value}
          problem={note.problem}
          longest={LONGEST_REASON}
          onChange={note.onChange}
        />
      ) : (
        <OffWhy>{t("setting.reason")}</OffWhy>
      )}
      {needsTwo ? <OffWhy>{t("setting.ask.two")}</OffWhy> : null}
      {setting.waiting === "unread" ? <OffWhy>{t("setting.waiting.unread")}</OffWhy> : null}
      <div>
        <Button type="primary" disabled={!online} onClick={review}>
          {t("staff.save")}
        </Button>
      </div>
      <DecisionDialog
        decision={decision}
        title={t(needsTwo ? "setting.ask.title" : "setting.save.title")}
        consequence={{
          changes: [needsTwo ? agreed : what],
          stays: [
            ...(needsTwo ? [t("setting.ask.stay", { before: words(before) })] : []),
            ...still.map((one) =>
              t("setting.save.planned", {
                value: words(one.value),
                date: dayWords(one.from, language),
              }),
            ),
            ...(placeId !== null
              ? [t("setting.save.onlyHere")]
              : setting.canDiffer
                ? [t("setting.save.others")]
                : []),
            t("setting.save.history"),
          ],
          told: [t(needsTwo ? "setting.ask.told" : "staff.happen.nobody")],
        }}
        safe={t("setting.save.safe")}
        confirm={t(needsTwo ? "setting.ask" : "setting.save")}
        onConfirm={() => {
          if (next === null) return;
          const { version } = setting;
          decision.send({ name, placeId, version, value: next, from, reason, needsTwo });
        }}
      >
        <p className={styles.strong}>{settingName(setting, messages)}</p>
      </DecisionDialog>
    </Section>
  );
}

export function SettingPage({ port, name, placeId }: SettingPageProps) {
  const messages = useLanguage();
  const { t, language } = messages;
  const { online, onLoaded, may } = useStaff();
  const now = useNow();
  const load = useCallback(
    (signal: AbortSignal) => port.load(name, placeId, signal),
    [port, name, placeId],
  );
  const record = useRecord<SettingDetails>({ load, online, onLoaded });
  const here = `setting:${name}:${placeId ?? "everywhere"}`;
  const [draft, setDraft] = useKept(`${here}:draft`, empty);
  const [again, setAgain] = useState("");
  const [plan, setPlan] = useState<PastValue | null>(null);
  const note = useNote(`${here}:why`);
  const takeBackNote = useNote(`${here}:takeBackWhy`);
  const version = record.state.kind === "ready" ? changeMark(record.state.value) : null;
  const saving = useDecision<SettingChange, unknown>({
    step: `${here}:save`,
    write: port.change,
    record,
    version,
    onDone: () => {
      setDraft(empty);
      setAgain("");
      note.clear();
    },
  });
  const takingBack = useDecision<SettingChange, unknown>({
    step: `${here}:takeBack`,
    write: port.change,
    record,
    version,
    onDone: takeBackNote.clear,
  });
  return (
    <RecordPage
      record={record}
      name={t("nav.settings")}
      back={{ href: settingsHref(placeId), label: t("nav.settings") }}
      head={(setting) => ({
        title: settingName(setting, messages),
        tag: <UsedTag isUsed={setting.isUsed} />,
        detail:
          placeId === null ? null : (
            <p>{t("settings.forPlace", { place: setting.placeName ?? t("settings.thisPlace") })}</p>
          ),
      })}
    >
      {(setting) => {
        const source = `settings.from.${setting.source}`;
        const words = (value: SettingDetails["value"]) => valueWords(value, setting, messages);
        const items = setting.history?.items ?? [];
        const kept = plan ? (valueBefore(items, plan.from)?.value ?? setting.value) : setting.value;
        const isPossible = placeId === null || setting.isPerPlace;
        const { needsTwo, waiting } = setting;
        const canChange = isPossible && setting.isUsed && may("settings.manage");
        const why = !isPossible
          ? t("setting.notHere")
          : !setting.isUsed
            ? t("setting.unused.body")
            : t("setting.noRight");
        return (
          <>
            <DecisionNews
              decision={saving}
              done={
                needsTwo
                  ? { title: t("setting.ask.done.title"), body: t("setting.ask.done.body") }
                  : { title: t("setting.save.done.title"), body: t("setting.save.done.body") }
              }
            />
            <DecisionNews
              decision={takingBack}
              done={
                needsTwo
                  ? { title: t("setting.ask.done.title"), body: t("setting.ask.done.body") }
                  : {
                      title: t("setting.takeBack.done.title"),
                      body: t("setting.takeBack.done.body"),
                    }
              }
            />
            <div className={styles.columns}>
              <div className={styles.main}>
                {waiting !== null && waiting !== "unread" ? (
                  <WaitingNotice setting={setting} waiting={waiting} />
                ) : canChange ? (
                  <ChangeForm
                    setting={setting}
                    placeId={placeId}
                    draft={draft}
                    onDraft={(change) => setDraft((one) => ({ ...one, ...change }))}
                    again={again}
                    onAgain={setAgain}
                    note={note}
                    decision={saving}
                  />
                ) : (
                  <Section title={t("settings.now")}>
                    <p>
                      <BigValue>{words(setting.value)}</BigValue>
                    </p>
                    <OffWhy>{why}</OffWhy>
                  </Section>
                )}
              </div>
              <div className={styles.aside}>
                <Section title={t("setting.meaning")}>
                  <DetailList
                    items={[
                      { label: t("settings.now"), value: words(setting.value) },
                      {
                        label: t("setting.source"),
                        value: hasMessage(source) ? t(source) : t("staff.notKnown"),
                      },
                    ]}
                  />
                  <p lang="en">{setting.description}</p>
                </Section>
                <History
                  setting={setting}
                  onTakeBack={
                    canChange && (waiting === null || waiting === "unread")
                      ? (one) => {
                          setPlan(one);
                          takingBack.open();
                        }
                      : null
                  }
                />
              </div>
            </div>
            <DecisionDialog
              decision={takingBack}
              title={t("setting.takeBack.title")}
              consequence={{
                changes: [
                  t(needsTwo ? "setting.takeBack.ask" : "setting.takeBack.change", {
                    date: dayWords(plan?.from ?? now, language),
                    value: words(kept),
                  }),
                ],
                stays: [t(needsTwo ? "setting.takeBack.askStay" : "setting.takeBack.stay")],
                told: [t(needsTwo ? "setting.ask.told" : "staff.happen.nobody")],
              }}
              safe={t("setting.takeBack.safe")}
              confirm={t(needsTwo ? "setting.ask" : "setting.takeBack")}
              onConfirm={() => {
                const reason = needsTwo ? takeBackNote.checked() : null;
                if (!plan || (needsTwo && reason === null)) return;
                const { version: seen } = setting;
                const back = { value: kept, from: plan.from, reason, needsTwo };
                takingBack.send({ name, placeId, version: seen, ...back });
              }}
            >
              {needsTwo ? (
                <NoteField
                  label={t("setting.reason.needed")}
                  value={takeBackNote.value}
                  problem={takeBackNote.problem}
                  longest={LONGEST_REASON}
                  onChange={takeBackNote.onChange}
                />
              ) : null}
            </DecisionDialog>
          </>
        );
      }}
    </RecordPage>
  );
}
