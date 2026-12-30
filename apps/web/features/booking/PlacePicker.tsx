"use client";

import { DownOutlined, SearchOutlined, UpOutlined } from "@ant-design/icons";
import { Button, Input, Radio } from "antd";
import { useId, useState } from "react";

import { AsOf } from "../../components/AsOf";
import { Field } from "../../components/Field";
import { OfflineNote } from "../../components/OfflineNote";
import { Pager } from "../../components/Pager";
import { PartFailed } from "../../components/PartFailed";
import { ProblemText } from "../../components/ProblemText";
import { formatSides, formatWeight } from "../../lib/format/parcel";
import { openingHoursLines } from "../../lib/format/openingHours";
import { placeLine } from "../../lib/format/place";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import styles from "./Booking.module.css";
import type { BookingRules } from "./model";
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
      <span>{placeLine(place.area, place.address, place.landmark)}</span>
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
  rules: BookingRules;
  /** The id of the list of areas to suggest. */
  areaList: string;
  online: boolean;
  /** False while the size of the parcel does not matter here, or is not known. */
  showsFit: boolean;
  onPick: (place: ChosenPlace) => void;
}

export function PlacePicker(props: PlacePickerProps) {
  const { port, kind, areaLabel, chosen, problem, isTooBig, showsFit, onPick } = props;
  const { rules, areaList, online } = props;
  const { t, plural } = useLanguage();
  const places = usePlaces({ places: port.places, kind, rules });
  const { state, reload, area, search, setSearch, choices, find, paging } = places;
  const [isOpen, setIsOpen] = useState(false);
  const cannotId = useId();
  const labelId = useId();
  const problemId = useId();
  const items = state.kind === "ready" ? state.value.items : [];
  const usable = items.filter((place) => !isTooBig(place));
  const unusable = items.filter(isTooBig);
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
              list={areaList}
              autoComplete="off"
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
      {choices.length > 0 ? (
        <div role="status" className={styles.fields}>
          <p className={styles.strong}>{t("book.place.which")}</p>
          <div className={styles.row}>
            {choices.map((one) => (
              <Button key={one} onClick={() => find(one)}>
                {one}
              </Button>
            ))}
          </div>
        </div>
      ) : null}
      {online ? null : <OfflineNote>{t("book.place.offline")}</OfflineNote>}
      <p id={labelId} className={styles.strong}>
        {chosen ? t("book.place.chosen", { place: chosen.name }) : t("book.place.choose")}
      </p>
      {problem ? <ProblemText id={problemId}>{t(problem)}</ProblemText> : null}
      {state.kind === "loading" ? <p role="status">{t("book.place.loading")}</p> : null}
      {state.kind === "failed" && online ? (
        <PartFailed text={t("book.place.failed")} failure={state.failure} onRetry={reload} />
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
        {usable.map((place) => (
          <Radio
            key={place.id}
            value={place.id}
            className={optionClass(place.id === chosen?.id)}
            {...(problem ? { "aria-invalid": true } : {})}
          >
            <PlaceWords place={place} isTooBig={false} showsFit={showsFit} />
          </Radio>
        ))}
      </Radio.Group>
      {kind === "LOCKER" && unusable.length > 0 && usable.length === 0 && !problem ? (
        <p role="status">{t("book.problem.tooBigForLocker")}</p>
      ) : null}
      {unusable.length > 0 ? (
        <div className={styles.options}>
          <div>
            <Button
              type="link"
              className={styles.change ?? ""}
              icon={isOpen ? <UpOutlined aria-hidden /> : <DownOutlined aria-hidden />}
              aria-expanded={isOpen}
              aria-controls={cannotId}
              onClick={() => setIsOpen(!isOpen)}
            >
              {plural("book.place.cannot", unusable.length)}
            </Button>
          </div>
          <ul id={cannotId} hidden={!isOpen} className={styles.pick}>
            {unusable.map((place) => (
              <li key={place.id} className={optionClass(false, true)}>
                <PlaceWords place={place} isTooBig showsFit={false} />
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {state.kind === "ready" ? <AsOf at={state.value.asOf} /> : null}
      <Pager label={t("book.place.pages")} {...paging} />
    </div>
  );
}
