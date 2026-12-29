"use client";

import { Button, Input } from "antd";
import { useCallback, useState } from "react";

import { Field } from "../../components/Field";
import { Section } from "../../components/Section";
import { AgainField } from "../../components/staff/AgainField";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isTenfold } from "../../components/staff/tenfold";
import { amountFrom, wholeFrom } from "../../components/staff/typed";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useRecord } from "../../components/staff/useRecord";
import { DetailList } from "../../components/DetailList";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import "../../lib/i18n/placeWords";
import { placeHref } from "../../lib/navigation/staffPaths";
import { noonOf } from "./HoursLines";
import type { PlaceDetails, PlacesPort, Terms } from "./port";

const MOST_PARCELS = 100_000;
const MOST_DAYS = 90;

type Sent = Parameters<PlacesPort["setTerms"]>[0];
type FieldName = "commission" | "parcels" | "days" | "from";
type Typed = Record<FieldName, string>;

const typedFrom = (terms: Terms | null, today: string): Typed => ({
  commission: terms ? String(terms.commission.minor / 100) : "",
  parcels: terms ? String(terms.mostParcels) : "",
  days: terms ? String(terms.mostDays) : "",
  from: today,
});

export function TermsPage({ port, placeId }: { port: PlacesPort; placeId: string }) {
  const { t } = useLanguage();
  const { online, onLoaded } = useStaff();
  const format = useTimeFormat();
  const now = useNow();
  const load = useCallback((signal: AbortSignal) => port.load(placeId, signal), [port, placeId]);
  const record = useRecord<PlaceDetails>({ load, online, onLoaded });
  const [draft, setDraft] = useKept<Partial<Typed>>(`place:${placeId}:terms`, {});
  const [again, setAgain] = useState<Partial<Record<FieldName, string>>>({});
  const [isAsked, setIsAsked] = useState(false);
  const found = record.state.kind === "ready" ? record.state.value.terms : null;
  const termsVersion = found?.state === "agreed" ? found.version : 0;
  const saving = useDecision<Sent, unknown>({
    step: `place:${placeId}:saveTerms`,
    write: port.setTerms,
    record,
    version: found ? termsVersion : null,
    onDone: () => {
      setDraft({});
      setAgain({});
      setIsAsked(false);
    },
  });
  const before = found?.state === "agreed" ? found.terms : null;
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Nairobi" }).format(now);
  const typed = { ...typedFrom(before, today), ...draft };

  const commission = amountFrom(typed.commission);
  const parcels = wholeFrom(typed.parcels, 1, MOST_PARCELS);
  const days = wholeFrom(typed.days, 1, MOST_DAYS);
  const from = /^\d{4}-\d{2}-\d{2}$/.test(typed.from) ? typed.from : null;
  /** The server lets new terms wait only while no terms are in force. */
  const startsLate = from !== null && from > today && before !== null && before.from <= today;
  const unlikely: Partial<Record<FieldName, { next: string; before: string; isMore: boolean }>> =
    {};
  if (before && commission && isTenfold(before.commission.minor, commission.minor)) {
    unlikely.commission = {
      next: formatMoney(commission),
      before: formatMoney(before.commission),
      isMore: commission.minor > before.commission.minor,
    };
  }
  if (before && parcels && isTenfold(before.mostParcels, parcels)) {
    unlikely.parcels = {
      next: String(parcels),
      before: String(before.mostParcels),
      isMore: parcels > before.mostParcels,
    };
  }
  const isRepeated = (name: "commission" | "parcels") =>
    !unlikely[name] ||
    (name === "commission"
      ? amountFrom(again.commission ?? "")?.minor === commission?.minor
      : wholeFrom(again.parcels ?? "", 1, MOST_PARCELS) === parcels);
  const problems: Record<FieldName, string | null> = {
    commission: commission ? null : t("staff.amount"),
    parcels: parcels ? null : t("staff.number", { least: 1, most: MOST_PARCELS }),
    days: days ? null : t("staff.number", { least: 1, most: MOST_DAYS }),
    from: startsLate
      ? t("staff.refused.terms_start_later.body")
      : from
        ? null
        : t("place.terms.from.problem"),
  };
  const terms: Terms | null =
    commission && parcels && days && from && !startsLate
      ? { commission, mostParcels: parcels, mostDays: days, from }
      : null;
  const canSave = terms !== null && isRepeated("commission") && isRepeated("parcels");

  const input = (name: FieldName, label: string, type: "text" | "date" = "text") => (
    <>
      <Field label={label} problem={isAsked ? problems[name] : null}>
        {(control) => (
          <Input
            {...control}
            type={type}
            {...(type === "text" ? { inputMode: "decimal" as const } : {})}
            autoComplete="off"
            value={typed[name]}
            onChange={(event) => {
              setDraft((one) => ({ ...one, [name]: event.target.value }));
              setAgain((one) => ({ ...one, [name]: "" }));
            }}
          />
        )}
      </Field>
      {unlikely[name] && (name === "commission" || name === "parcels") ? (
        <AgainField
          {...unlikely[name]}
          value={again[name] ?? ""}
          isWrong={isAsked && !isRepeated(name)}
          onChange={(value) => setAgain((one) => ({ ...one, [name]: value }))}
        />
      ) : null}
    </>
  );

  return (
    <RecordPage
      record={record}
      name={t("place.terms")}
      back={{ href: placeHref(placeId), label: t("places.place") }}
      head={(place) => ({ title: t("place.terms.title", { name: place.name }) })}
    >
      {(place) =>
        place.terms === null ? (
          <p>{t("place.terms.unread")}</p>
        ) : (
          <>
            <DecisionNews
              decision={saving}
              done={{ title: t("place.terms.done.title"), body: t("place.terms.done.body") }}
            />
            <div className={styles.columns}>
              <div className={styles.main}>
                <Section title={t("place.terms.new")}>
                  {input("commission", t("place.terms.paidIn"))}
                  {input("parcels", t("place.terms.parcels"))}
                  <p className={styles.quiet}>{t("place.terms.passing")}</p>
                  {input("days", t("place.terms.days"))}
                  {input("from", t("place.terms.start"), "date")}
                  <div>
                    <Button
                      type="primary"
                      disabled={!online}
                      onClick={() => {
                        setIsAsked(true);
                        if (canSave) saving.open();
                      }}
                    >
                      {t("staff.save")}
                    </Button>
                  </div>
                </Section>
              </div>
              <div className={styles.aside}>
                <Section title={t("place.terms.saved")}>
                  {before ? (
                    <DetailList
                      items={[
                        { label: t("place.terms.paid"), value: formatMoney(before.commission) },
                        { label: t("place.terms.parcels"), value: String(before.mostParcels) },
                        { label: t("place.terms.days"), value: String(before.mostDays) },
                        { label: t("place.terms.from"), value: format.date(noonOf(before.from)) },
                      ]}
                    />
                  ) : (
                    <p>{t("place.terms.none")}</p>
                  )}
                </Section>
              </div>
            </div>
            <DecisionDialog
              decision={saving}
              title={t("place.terms.save.title")}
              consequence={{
                changes: [t("place.terms.save.change"), t("place.terms.save.fewer")],
                stays: [t("place.terms.save.stay")],
                told: [t("staff.happen.nobody")],
              }}
              safe={t("place.hours.save.safe")}
              confirm={t("place.terms.save")}
              onConfirm={() => {
                if (terms) saving.send({ placeId, version: termsVersion, terms });
              }}
            >
              {terms ? (
                <DetailList
                  items={[
                    { label: t("place.terms.paid"), value: formatMoney(terms.commission) },
                    { label: t("place.terms.parcels"), value: String(terms.mostParcels) },
                    { label: t("place.terms.days"), value: String(terms.mostDays) },
                    { label: t("place.terms.start"), value: format.date(noonOf(terms.from)) },
                  ]}
                />
              ) : null}
            </DecisionDialog>
          </>
        )
      }
    </RecordPage>
  );
}
