"use client";

import { CloseOutlined, PlusOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";
import { useCallback, useMemo, useState } from "react";

import { ProblemText } from "../../components/ProblemText";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useRecord } from "../../components/staff/useRecord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import "../../lib/i18n/placeWords";
import type { Language } from "../../lib/i18n/translate";
import { placeHref } from "../../lib/navigation/staffPaths";
import { HoursLines } from "./HoursLines";
import { type HoursProblem, scheduleProblems } from "./model";
import type { Hours, PlaceDetails, PlacesPort, Schedule } from "./port";

const WEEK = [0, 1, 2, 3, 4, 5, 6] as const;
const A_MONDAY = Date.UTC(2024, 0, 1);
const DAY = 24 * 60 * 60_000;
const usual: Hours = { opens: "08:00", closes: "18:00" };
const nothing: Schedule = { weekly: [], days: [] };

function dayName(weekday: number, language: Language): string {
  const locale = language === "sw" ? "sw-KE" : "en-GB";
  const names = new Intl.DateTimeFormat(locale, { weekday: "long", timeZone: "UTC" });
  return names.format(A_MONDAY + weekday * DAY);
}

interface TimesProps {
  name: string;
  hours: Hours;
  onChange: (hours: Hours) => void;
  onRemove: () => void;
}

function Times({ name, hours, onChange, onRemove }: TimesProps) {
  const { t } = useLanguage();
  return (
    <div className={styles.line}>
      {(["opens", "closes"] as const).map((end) => (
        <Input
          key={end}
          type="time"
          className={styles.time ?? ""}
          aria-label={`${name}: ${t(`place.hours.${end}`)}`}
          value={hours[end]}
          onChange={(event) => onChange({ ...hours, [end]: event.target.value })}
        />
      ))}
      <Button
        icon={<CloseOutlined aria-hidden />}
        aria-label={`${name}: ${t("place.hours.remove")}`}
        onClick={onRemove}
      />
    </div>
  );
}

interface EditorProps {
  schedule: Schedule;
  problems: ReturnType<typeof scheduleProblems> | null;
  onChange: (schedule: Schedule) => void;
}

function Editor({ schedule, problems, onChange }: EditorProps) {
  const { t, language } = useLanguage();
  const { weekly, days } = schedule;
  const said = (problem: HoursProblem | undefined) =>
    problem ? <ProblemText>{t(`place.hours.problem.${problem}`)}</ProblemText> : null;
  return (
    <>
      <Section title={t("place.hours.week")}>
        <p className={styles.quiet}>{t("place.hours.midnight")}</p>
        {WEEK.map((weekday) => {
          const name = dayName(weekday, language);
          const own = weekly.flatMap((one, index) =>
            one.weekday === weekday ? [{ one, index }] : [],
          );
          return (
            <fieldset key={weekday} className={styles.fieldset}>
              <legend>{name}</legend>
              {own.length === 0 ? <span>{t("place.hours.closed")}</span> : null}
              {own.map(({ one, index }) => (
                <Times
                  key={index}
                  name={name}
                  hours={one}
                  onChange={({ opens, closes }) =>
                    onChange({
                      ...schedule,
                      weekly: weekly.map((other, at) =>
                        at === index ? { weekday, opens, closes } : other,
                      ),
                    })
                  }
                  onRemove={() =>
                    onChange({ ...schedule, weekly: weekly.filter((_, at) => at !== index) })
                  }
                />
              ))}
              {said(problems?.week.get(weekday))}
              <div>
                <Button
                  icon={<PlusOutlined aria-hidden />}
                  aria-label={`${name}: ${t("place.hours.add")}`}
                  onClick={() =>
                    onChange({ ...schedule, weekly: [...weekly, { weekday, ...usual }] })
                  }
                >
                  {t("place.hours.add")}
                </Button>
              </div>
            </fieldset>
          );
        })}
      </Section>
      <Section title={t("place.hours.days")}>
        <p className={styles.quiet}>{t("place.hours.days.hint")}</p>
        {days.map(({ date, hours }, index) => {
          const name = date || t("place.hours.day");
          const change = (next: Schedule["days"][number]) =>
            onChange({ ...schedule, days: days.map((one, at) => (at === index ? next : one)) });
          return (
            <fieldset key={index} className={styles.fieldset}>
              <legend>{t("place.hours.dayNumber", { number: index + 1 })}</legend>
              <div className={styles.line}>
                <Input
                  type="date"
                  className={styles.date ?? ""}
                  aria-label={t("place.hours.day")}
                  value={date}
                  onChange={(event) => change({ date: event.target.value, hours })}
                />
                <Button
                  aria-pressed={hours === null}
                  onClick={() => change({ date, hours: hours ? null : usual })}
                >
                  {t(hours ? "place.hours.closeDay" : "place.hours.openDay")}
                </Button>
              </div>
              {hours ? (
                <Times
                  name={name}
                  hours={hours}
                  onChange={(next) => change({ date, hours: next })}
                  onRemove={() => change({ date, hours: null })}
                />
              ) : (
                <span>{t("place.hours.closedAllDay")}</span>
              )}
              {said(problems?.dates.get(index))}
              <div>
                <Button
                  aria-label={`${name}: ${t("place.hours.forget")}`}
                  onClick={() =>
                    onChange({ ...schedule, days: days.filter((_, at) => at !== index) })
                  }
                >
                  {t("place.hours.forget")}
                </Button>
              </div>
            </fieldset>
          );
        })}
        <Button
          icon={<PlusOutlined aria-hidden />}
          onClick={() => onChange({ ...schedule, days: [...days, { date: "", hours: null }] })}
        >
          {t("place.hours.addDay")}
        </Button>
      </Section>
    </>
  );
}

type Sent = Parameters<PlacesPort["setHours"]>[0];

export function HoursPage({ port, placeId }: { port: PlacesPort; placeId: string }) {
  const { t } = useLanguage();
  const { online, onLoaded } = useStaff();
  const load = useCallback((signal: AbortSignal) => port.load(placeId, signal), [port, placeId]);
  const record = useRecord<PlaceDetails>({ load, online, onLoaded });
  /** What the person made of the hours. Null until they change something. */
  const [draft, setDraft] = useKept<Schedule | null>(`place:${placeId}:hours`, null);
  const [isAsked, setIsAsked] = useState(false);
  const saving = useDecision<Sent, unknown>({
    step: `place:${placeId}:saveHours`,
    write: port.setHours,
    record,
    onDone: () => {
      setDraft(null);
      setIsAsked(false);
    },
  });
  const saved = record.state.kind === "ready" ? record.state.value.schedule : null;
  const schedule = draft ?? saved ?? nothing;
  const problems = useMemo(() => scheduleProblems(schedule), [schedule]);
  const isClosedAlways = schedule.weekly.length === 0 && schedule.days.every((one) => !one.hours);
  return (
    <RecordPage
      record={record}
      name={t("place.hours")}
      back={{ href: placeHref(placeId), label: t("places.place") }}
      head={(place) => ({ title: t("place.hours.title", { name: place.name }) })}
    >
      {(place) =>
        place.schedule === null ? (
          <p>{t("place.hours.unread")}</p>
        ) : (
          <>
            <DecisionNews
              decision={saving}
              done={{ title: t("place.hours.done.title"), body: t("place.hours.done.body") }}
            />
            <div className={styles.columns}>
              <div className={styles.main}>
                <Editor
                  schedule={schedule}
                  problems={isAsked ? problems : null}
                  onChange={setDraft}
                />
                {isAsked && problems.hasAny ? (
                  <ProblemText>{t("place.hours.problem.some")}</ProblemText>
                ) : null}
                <div className={styles.line}>
                  <Button
                    type="primary"
                    disabled={!online || draft === null}
                    onClick={() => {
                      setIsAsked(true);
                      if (!problems.hasAny) saving.open();
                    }}
                  >
                    {t("staff.save")}
                  </Button>
                  {draft ? (
                    <Button onClick={() => setDraft(null)}>{t("place.hours.startAgain")}</Button>
                  ) : null}
                </div>
              </div>
              <div className={styles.aside}>
                <Section title={t("place.hours.saved")}>
                  <HoursLines schedule={place.schedule} />
                </Section>
              </div>
            </div>
            <DecisionDialog
              decision={saving}
              title={t("place.hours.save.title")}
              consequence={{
                changes: [
                  t("place.hours.save.change"),
                  ...(isClosedAlways ? [t("place.hours.save.never")] : []),
                ],
                stays: [t("place.hours.save.stay")],
                told: [t("staff.happen.nobody")],
              }}
              safe={t("place.hours.save.safe")}
              confirm={t("place.hours.save")}
              onConfirm={() => saving.send({ placeId, version: place.version, schedule })}
            >
              <HoursLines schedule={schedule} />
            </DecisionDialog>
          </>
        )
      }
    </RecordPage>
  );
}
