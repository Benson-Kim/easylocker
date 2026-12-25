"use client";

import { SearchOutlined } from "@ant-design/icons";
import { Button, Input, Radio } from "antd";
import { useId } from "react";

import { AsOf } from "../../components/AsOf";
import { Field } from "../../components/Field";
import { Pager } from "../../components/Pager";
import { formatSides, formatWeight } from "../../lib/format/parcel";
import { openingHoursLines } from "../../lib/format/openingHours";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import styles from "./Booking.module.css";
import { optionClass } from "./optionClass";
import type { BookingPort, ChosenPlace, Place, PlaceKind } from "./port";
import { usePlaces } from "./usePlaces";

interface PlaceWordsProps {
  place: Place;
  isTooBig: boolean;
  showsFit: boolean;
}

function PlaceWords({ place, isTooBig, showsFit }: PlaceWordsProps) {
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
      <span>
        {isTooBig ? t("book.problem.tooBig") : showsFit ? t("book.fits") : null}
        {isTooBig
          ? ` ${t("book.tooBig.limit", { sides: formatSides(place.limit), weight: formatWeight(place.limit.weightG) })}`
          : null}
      </span>
    </span>
  );
}

export interface PlacePickerProps {
  port: BookingPort;
  kind: PlaceKind;
  areaLabel: MessageKey;
  chosen: ChosenPlace | null;
  problem: MessageKey | undefined;
  isTooBig: (place: Place) => boolean;
  /** False while the size of the parcel does not matter here, or is not known. */
  showsFit: boolean;
  onPick: (place: ChosenPlace) => void;
}

export function PlacePicker(props: PlacePickerProps) {
  const { port, kind, areaLabel, chosen, problem, isTooBig, showsFit, onPick } = props;
  const { t } = useLanguage();
  const { state, reload, area, search, setSearch, find, paging } = usePlaces(port.places, kind);
  const labelId = useId();
  const problemId = useId();
  const items = state.kind === "ready" ? state.value.items : [];
  const pick = (id: string) => {
    const place = items.find((one) => one.id === id);
    if (!place) return;
    const { name, limit } = place;
    onPick({ id, name, area: place.area, limit });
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
        <Field label={t(areaLabel)} hint={t("book.place.area.hint")}>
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
        {chosen ? t("book.place.chosen", { place: chosen.name }) : t("book.place.choose")}
      </p>
      {problem ? (
        <p id={problemId} role="alert" className={styles.problem}>
          {t(problem)}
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
        {...(problem ? { "aria-describedby": problemId } : {})}
        value={chosen?.id ?? null}
        onChange={(event) => pick(event.target.value as string)}
      >
        {items.map((place) => {
          const cannotHold = isTooBig(place);
          return (
            <Radio
              key={place.id}
              value={place.id}
              disabled={cannotHold}
              className={optionClass(place.id === chosen?.id, cannotHold)}
              {...(problem ? { "aria-invalid": true } : {})}
            >
              <PlaceWords place={place} isTooBig={cannotHold} showsFit={showsFit} />
            </Radio>
          );
        })}
      </Radio.Group>
      {state.kind === "ready" ? <AsOf at={state.value.asOf} /> : null}
      <Pager label={t("book.place.pages")} {...paging} />
    </div>
  );
}
