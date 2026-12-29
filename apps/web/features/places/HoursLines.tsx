"use client";

import { DetailList } from "../../components/DetailList";
import { hoursWords, openingHoursLines } from "../../lib/format/openingHours";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import "../../lib/i18n/placeWords";
import type { Schedule } from "./port";

/** Noon, so that no time zone turns the date into the one beside it. */
export const noonOf = (date: string) => Date.parse(`${date}T12:00:00Z`);

export function HoursLines({ schedule }: { schedule: Schedule }) {
  const { t, language } = useLanguage();
  const format = useTimeFormat();
  const lines = openingHoursLines(schedule.weekly, language);
  if (lines.length === 0 && schedule.days.length === 0) return <p>{t("place.hours.none")}</p>;
  return (
    <DetailList
      items={[
        ...lines.map(({ days, hours }) => ({ label: days, value: hours })),
        ...schedule.days.map(({ date, hours }) => ({
          label: format.date(noonOf(date)),
          value: hours ? hoursWords(hours, language) : t("place.hours.closed"),
        })),
      ]}
    />
  );
}
