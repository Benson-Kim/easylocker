"use client";

import { Button, Checkbox, Input, Select } from "antd";
import { useCallback, useState } from "react";

import { Field } from "../../components/Field";
import { PageHeader } from "../../components/PageHeader";
import { OfflineNote } from "../../components/OfflineNote";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { wholeFrom } from "../../components/staff/typed";
import { SignedInAgain } from "../../components/staff/SignedInAgain";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import "../../lib/i18n/placeWords";
import { useLoad } from "../../lib/useLoad";
import { positionFrom } from "./model";
import type { NewPlace, PlaceCan, PlacesPort } from "./port";

export interface AddPlaceProps {
  port: PlacesPort;
  /** The organisation the place will belong to, which nobody can change later. */
  owner: string;
  onAdded: (placeId: string) => void;
}

const texts = ["name", "shortName", "address", "landmark", "position"] as const;
const sizes = ["length", "width", "height", "weight"] as const;
type TextName = (typeof texts)[number] | (typeof sizes)[number];
const abilities = ["checksId", "letsBuyerLook", "takesPayment", "prints"] as const;
const SHORT_NAME = /^[A-Z0-9-]{2,20}$/;
const LONGEST = 200;
const MOST_CM = 500;
const MOST_KG = 500;

const noText = Object.fromEntries([...texts, ...sizes].map((one) => [one, ""])) as Record<
  TextName,
  string
>;
const noAbility: PlaceCan = {
  takesPayment: false,
  checksId: false,
  prints: false,
  letsBuyerLook: false,
};

export function AddPlace({ port, owner, onAdded }: AddPlaceProps) {
  const { t } = useLanguage();
  const { online } = useStaff();
  const { state: areas } = useLoad(
    useCallback((signal: AbortSignal) => port.areas(signal), [port]),
  );
  const [kind, setKind] = useKept<NewPlace["kind"] | null>("place:new:kind", null);
  const [text, setText] = useKept("place:new:text", noText);
  const [area, setArea] = useKept<string | null>("place:new:area", null);
  const [can, setCan] = useKept("place:new:can", noAbility);
  const [isAsked, setIsAsked] = useState(false);
  const adding = useDecision({
    step: "place:new:add",
    write: port.add,
    record: null,
    onDone: ({ placeId }: { placeId: string }) => onAdded(placeId),
  });

  const whole = (name: (typeof sizes)[number], most: number) => wholeFrom(text[name], 1, most);
  const [length, width, height] = (["length", "width", "height"] as const).map((one) =>
    whole(one, MOST_CM),
  );
  const weight = whole("weight", MOST_KG);
  const position = positionFrom(text.position);
  const shortName = text.shortName.trim().toUpperCase();
  const needed = (value: string) => (value.trim() === "" ? t("place.add.needed") : null);
  const cm = t("staff.number", { least: 1, most: MOST_CM });
  const problems: Record<TextName | "kind" | "area", string | null> = {
    kind: kind ? null : t("story.choose"),
    name: needed(text.name),
    shortName: SHORT_NAME.test(shortName) ? null : t("place.add.shortName.problem"),
    address: needed(text.address),
    landmark: null,
    area: area ? null : t("place.add.needed"),
    position: position ? null : t("place.add.position.problem"),
    length: length ? null : cm,
    width: width ? null : cm,
    height: height ? null : cm,
    weight: weight ? null : t("staff.number", { least: 1, most: MOST_KG }),
  };
  const place: NewPlace | null =
    kind &&
    area &&
    position &&
    length &&
    width &&
    height &&
    weight &&
    Object.values(problems).every((one) => one === null)
      ? {
          kind,
          area,
          position,
          can,
          shortName,
          name: text.name.trim(),
          address: text.address.trim(),
          landmark: text.landmark.trim(),
          biggest: {
            lengthMm: length * 10,
            widthMm: width * 10,
            heightMm: height * 10,
            weightG: weight * 1000,
          },
        }
      : null;

  const input = (name: TextName, hint?: string) => (
    <Field label={t(`place.add.${name}`)} hint={hint} problem={isAsked ? problems[name] : null}>
      {(control) => (
        <Input
          {...control}
          maxLength={LONGEST}
          autoComplete="off"
          value={text[name]}
          onChange={(event) => setText((one) => ({ ...one, [name]: event.target.value }))}
        />
      )}
    </Field>
  );

  return (
    <>
      <PageHeader
        title={t("places.add")}
        back={{ href: "/places", label: t("nav.places") }}
        detail={<p className={styles.quiet}>{t("place.add.intro")}</p>}
      />
      <SignedInAgain version={null} />
      {online ? null : <OfflineNote>{t("staff.offline")}</OfflineNote>}
      <Section title={t("place.add.what")}>
        <Options
          legend={t("places.kind")}
          value={kind}
          options={(["point", "desk", "hub"] as const).map((value) => ({
            value,
            label: t(`places.kind.${value}`),
            help: t(`place.add.kind.${value}`),
          }))}
          problem={isAsked ? problems.kind : null}
          onChange={setKind}
        />
        <OffWhy>{t("place.add.owner", { owner })}</OffWhy>
        {input("name", t("place.add.name.hint"))}
        {input("shortName", t("place.add.shortName.hint"))}
      </Section>
      <Section title={t("place.where")}>
        {input("address")}
        {input("landmark", t("place.add.landmark.hint"))}
        <Field label={t("places.area")} problem={isAsked ? problems.area : null}>
          {(control) => (
            <Select<string>
              {...control}
              showSearch
              value={area}
              loading={areas.kind === "loading"}
              notFoundContent={t(
                areas.kind === "failed" ? "place.add.areas.failed" : "places.empty.title",
              )}
              onChange={setArea}
              options={
                areas.kind === "ready"
                  ? areas.value.map(({ name, town }) => ({
                      value: name,
                      label: name === town ? name : `${name}, ${town}`,
                    }))
                  : []
              }
            />
          )}
        </Field>
        {input("position", t("place.add.position.hint"))}
      </Section>
      <Section title={t("place.biggest")}>
        <div className={styles.pair}>
          {input("length")}
          {input("width")}
          {input("height")}
          {input("weight")}
        </div>
      </Section>
      <Section title={t("place.can")}>
        <div className={styles.options}>
          {abilities.map((one) => (
            <Checkbox
              key={one}
              className={styles.option ?? ""}
              checked={can[one]}
              onChange={(event) => setCan((before) => ({ ...before, [one]: event.target.checked }))}
            >
              {t(`place.add.can.${one}`)}
            </Checkbox>
          ))}
        </div>
      </Section>
      <div>
        <Button
          type="primary"
          disabled={!online}
          onClick={() => {
            setIsAsked(true);
            if (place) adding.openAbout(JSON.stringify(place));
          }}
        >
          {t("staff.save")}
        </Button>
      </div>
      <DecisionDialog
        decision={adding}
        title={t("place.add.title", { name: text.name.trim() })}
        consequence={{
          changes: [t("place.add.change")],
          stays: [t("place.add.stay")],
          told: [t("staff.happen.nobody")],
        }}
        safe={t("place.add.safe")}
        confirm={t("places.add")}
        lookAt="/places"
        onConfirm={() => {
          if (place) adding.send(place);
        }}
      />
    </>
  );
}
