"use client";

import { SearchOutlined } from "@ant-design/icons";
import { Button, Input, Radio } from "antd";
import { useId } from "react";

import { Field } from "../../components/Field";
import { Pager } from "../../components/Pager";
import { openingHoursLines } from "../../lib/format/openingHours";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { placeProblems } from "./model";
import type { BookingPort, DestinationKind, Place, PlaceKind } from "./port";
import type { BookingWorkflow } from "./useBooking";
import { usePlaces } from "./usePlaces";

const KINDS = [
  { value: "DOOR", label: "destination.door" },
  { value: "POINT", label: "destination.point" },
  { value: "LOCKER", label: "destination.locker" },
] as const;

function PlaceWords({ place, isTooBig }: { place: Place; isTooBig: boolean }) {
  const { t, language } = useLanguage();
  const hours = openingHoursLines(place.hours, language);
  return (
    <span className={styles.optionWords}>
      <span className={styles.optionTitle}>{place.name}</span>
      <span>{[place.area, place.address, place.landmark].filter(Boolean).join(", ")}</span>
      {hours.map((line) => (
        <span key={line.days} className={styles.quiet}>
          {t("hours.line", { ...line })}
        </span>
      ))}
      <span>{t(place.isOpenNow ? "book.place.openNow" : "book.place.closedNow")}</span>
      {isTooBig ? <span className={styles.problem}>{t("book.problem.tooBig")}</span> : null}
    </span>
  );
}

interface PlaceFieldsProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  kind: PlaceKind;
}

function PlaceFields({ workflow, port, kind }: PlaceFieldsProps) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const { state, reload, area, search, setSearch, find, paging } = usePlaces(port.places, kind);
  const labelId = useId();
  const problemId = useId();
  const items = state.kind === "ready" ? state.value.items : [];
  const pick = (id: string) => {
    const place = items.find((one) => one.id === id);
    if (!place) return;
    const { name, limit } = place;
    change({ place: { id, name, area: place.area, limit } });
  };
  return (
    <div className={styles.fields}>
      <form
        role="search"
        className={styles.fields}
        onSubmit={(event) => {
          event.preventDefault();
          find(search);
        }}
      >
        <Field label={t("book.place.area")} hint={t("book.place.area.hint")}>
          {(control) => (
            <Input
              {...control}
              maxLength={120}
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          )}
        </Field>
        <div className={styles.row}>
          <Button htmlType="submit" icon={<SearchOutlined aria-hidden />}>
            {t("book.place.find")}
          </Button>
          {area ? <Button onClick={() => find("")}>{t("book.place.showAll")}</Button> : null}
        </div>
      </form>
      <p id={labelId} className={styles.strong}>
        {form.place ? t("book.place.chosen", { place: form.place.name }) : t("book.place.choose")}
      </p>
      {problems.place ? (
        <p id={problemId} role="alert" className={styles.problem}>
          {t(problems.place)}
        </p>
      ) : null}
      {state.kind === "loading" ? <p role="status">{t("book.place.loading")}</p> : null}
      {state.kind === "failed" ? (
        <div role="alert" className={styles.fields}>
          <p>{t("book.place.failed")}</p>
          <div>
            <Button onClick={reload}>{t("action.tryAgain")}</Button>
          </div>
        </div>
      ) : null}
      {state.kind === "ready" && items.length === 0 ? (
        <p role="status">{t(area ? "book.place.noneInArea" : "book.place.none", { area })}</p>
      ) : null}
      <Radio.Group
        className={styles.options ?? ""}
        aria-labelledby={labelId}
        {...(problems.place ? { "aria-describedby": problemId } : {})}
        value={form.place?.id ?? null}
        onChange={(event) => pick(event.target.value as string)}
      >
        {items.map((place) => {
          const isTooBig = placeProblems(form, place.limit).length > 0;
          return (
            <Radio
              key={place.id}
              value={place.id}
              disabled={isTooBig}
              className={styles.option ?? ""}
              {...(problems.place ? { "aria-invalid": true } : {})}
            >
              <PlaceWords place={place} isTooBig={isTooBig} />
            </Radio>
          );
        })}
      </Radio.Group>
      <Pager label={t("book.place.pages")} {...paging} />
    </div>
  );
}

const doorFields = [
  { name: "toArea", label: "book.toArea", hint: "book.toArea.hint", maxLength: 120 },
  { name: "address", label: "book.address", hint: "book.address.hint", maxLength: 500 },
  { name: "landmark", label: "book.landmark", hint: undefined, maxLength: 200 },
] as const;

function DoorFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  return doorFields.map(({ name, label, hint, maxLength }) => {
    const problem = problems[name];
    return (
      <Field key={name} label={t(label)} hint={hint && t(hint)} problem={problem && t(problem)}>
        {(control) => (
          <Input
            {...control}
            autoComplete="off"
            maxLength={maxLength}
            value={form[name]}
            onChange={(event) => change({ [name]: event.target.value })}
          />
        )}
      </Field>
    );
  });
}

export function DestinationFields({
  workflow,
  port,
}: {
  workflow: BookingWorkflow;
  port: BookingPort;
}) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const kindId = useId();
  return (
    <div className={styles.fields}>
      <Field
        label={t("book.fromArea")}
        hint={t("book.fromArea.hint")}
        problem={problems.fromArea && t(problems.fromArea)}
      >
        {(control) => (
          <Input
            {...control}
            autoComplete="off"
            maxLength={120}
            value={form.fromArea}
            onChange={(event) => change({ fromArea: event.target.value })}
          />
        )}
      </Field>
      <div className={styles.fields}>
        <p id={kindId} className={styles.strong}>
          {t("book.kind")}
        </p>
        <Radio.Group
          className={styles.options ?? ""}
          aria-labelledby={kindId}
          value={form.kind}
          onChange={(event) =>
            change({ kind: event.target.value as DestinationKind, place: null, service: null })
          }
        >
          {KINDS.map(({ value, label }) => (
            <Radio key={value} value={value} className={styles.option ?? ""}>
              {t(label)}
            </Radio>
          ))}
        </Radio.Group>
      </div>
      {form.kind === "DOOR" ? (
        <DoorFields workflow={workflow} />
      ) : (
        <PlaceFields key={form.kind} workflow={workflow} port={port} kind={form.kind} />
      )}
    </div>
  );
}
