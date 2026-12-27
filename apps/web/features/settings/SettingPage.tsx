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
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isTenfold } from "../../components/staff/tenfold";
import { type Decision, useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useRecord } from "../../components/staff/useRecord";
import { useNow } from "../../lib/clock/ClockProvider";
import { startOfDay } from "../../lib/format/days";
import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasMessage } from "../../lib/i18n/translate";
import { dayWords, History } from "./History";
import {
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
const empty: Draft = { text: "", start: "now", day: "" };

interface FormProps {
  setting: SettingDetails;
  placeId: string | null;
  draft: Draft;
  onDraft: (change: Partial<Draft>) => void;
  /** An unlikely value typed a second time. */
  again: string;
  onAgain: (again: string) => void;
  decision: Decision<SettingChange>;
}

function ChangeForm({ setting, placeId, draft, onDraft, again, onAgain, decision }: FormProps) {
  const messages = useLanguage();
  const { t, language } = messages;
  const { online } = useStaff();
  const now = useNow();
  const [isAsked, setIsAsked] = useState(false);
  const { name, kind, least, most, currency, value: before } = setting;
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

  return (
    <Section title={t("setting.new")}>
      <div className={styles.oldNew}>
        <div className={styles.value}>
          <span className={styles.quiet}>{t("settings.now")}</span>
          <BigValue>{words(before)}</BigValue>
        </div>
        <div className={`${styles.value} ${styles.valueNew}`}>
          <span className={styles.quiet}>{t("setting.new")}</span>
          <BigValue>{next === null ? "–" : words(next)}</BigValue>
        </div>
      </div>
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
      <OffWhy>{t("setting.reason")}</OffWhy>
      <div>
        <Button
          type="primary"
          disabled={!online}
          onClick={() => {
            setIsAsked(true);
            if (canSend) decision.open();
          }}
        >
          {t("staff.save")}
        </Button>
      </div>
      <DecisionDialog
        decision={decision}
        title={t("setting.save.title")}
        consequence={{
          changes: [
            next === null
              ? ""
              : from === null
                ? t("setting.save.now", { next: words(next) })
                : t("setting.save.later", {
                    date: dayWords(from, language),
                    next: words(next),
                    before: words(before),
                  }),
          ],
          stays: [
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
          told: [t("staff.happen.nobody")],
        }}
        safe={t("setting.save.safe")}
        confirm={t("setting.save")}
        onConfirm={() => {
          if (next === null) return;
          decision.send({ name, placeId, version: setting.version, value: next, from });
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
  const saving = useDecision<SettingChange, unknown>({
    step: `${here}:save`,
    write: port.change,
    record,
    onDone: () => {
      setDraft(empty);
      setAgain("");
    },
  });
  const takingBack = useDecision<SettingChange, unknown>({
    step: `${here}:takeBack`,
    write: port.change,
    record,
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
              done={{ title: t("setting.save.done.title"), body: t("setting.save.done.body") }}
            />
            <DecisionNews
              decision={takingBack}
              done={{
                title: t("setting.takeBack.done.title"),
                body: t("setting.takeBack.done.body"),
              }}
            />
            <div className={styles.columns}>
              <div className={styles.main}>
                {canChange ? (
                  <ChangeForm
                    setting={setting}
                    placeId={placeId}
                    draft={draft}
                    onDraft={(change) => setDraft((one) => ({ ...one, ...change }))}
                    again={again}
                    onAgain={setAgain}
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
                    canChange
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
                  t("setting.takeBack.change", {
                    date: dayWords(plan?.from ?? now, language),
                    value: words(kept),
                  }),
                ],
                stays: [t("setting.takeBack.stay")],
                told: [t("staff.happen.nobody")],
              }}
              safe={t("setting.takeBack.safe")}
              confirm={t("setting.takeBack")}
              onConfirm={() => {
                if (!plan) return;
                const { version } = setting;
                takingBack.send({ name, placeId, version, value: kept, from: plan.from });
              }}
            />
          </>
        );
      }}
    </RecordPage>
  );
}
