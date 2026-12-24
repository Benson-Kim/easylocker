"use client";

import { Input, Radio } from "antd";
import { useId } from "react";

import { Field } from "../../components/Field";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { CollectionAddressFields } from "./CollectionAddressFields";
import { placeProblems } from "./model";
import { PlacePicker } from "./PlacePicker";
import type { BookingPort, DestinationKind } from "./port";
import type { BookingWorkflow } from "./useBooking";

const KINDS = [
  { value: "DOOR", label: "destination.door" },
  { value: "POINT", label: "destination.point" },
  { value: "LOCKER", label: "destination.locker" },
] as const;

const doorFields = [
  { name: "toArea", label: "book.toArea", hint: "book.toArea.hint", maxLength: 120 },
  { name: "address", label: "book.address", hint: "book.address.hint", maxLength: 500 },
  { name: "landmark", label: "book.landmark", hint: undefined, maxLength: 200 },
] as const;

function DoorFields({ workflow, areaList }: { workflow: BookingWorkflow; areaList: string }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  return doorFields.map(({ name, label, hint, maxLength }) => {
    const problem = problems[name];
    return (
      <Field key={name} label={t(label)} hint={hint && t(hint)} problem={problem && t(problem)}>
        {(control) => (
          <Input
            {...control}
            {...(name === "toArea" ? { list: areaList } : {})}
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

function HandOverFields({ workflow, port }: { workflow: BookingWorkflow; port: BookingPort }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const labelId = useId();
  return (
    <div role="group" aria-labelledby={labelId} className={styles.fields}>
      <p id={labelId} className={styles.strong}>
        {t("book.handOver")}
      </p>
      <Radio.Group
        className={styles.options ?? ""}
        aria-labelledby={labelId}
        value={form.isDroppedOff}
        onChange={(event) =>
          change({ isDroppedOff: event.target.value as boolean, dropOff: form.dropOff })
        }
      >
        <Radio value={false} className={styles.option ?? ""}>
          {t("book.handOver.rider")}
        </Radio>
        <Radio
          value={true}
          className={styles.option ?? ""}
          {...(problems.dropOff && !form.isDroppedOff ? { "aria-invalid": true } : {})}
        >
          <span className={styles.optionWords}>
            <span>{t("book.handOver.self")}</span>
            <span className={styles.quiet}>{t("book.handOver.self.hint")}</span>
          </span>
        </Radio>
      </Radio.Group>
      {problems.dropOff && !form.isDroppedOff ? (
        <p role="alert" className={styles.problem}>
          {t(problems.dropOff)}
        </p>
      ) : null}
      {form.isDroppedOff ? (
        <PlacePicker
          port={port}
          kind="POINT"
          areaLabel="book.handOver.area"
          chosen={form.dropOff}
          problem={problems.dropOff}
          isTooBig={() => false}
          onPick={(dropOff) => change({ dropOff })}
        />
      ) : null}
    </div>
  );
}

export interface DestinationFieldsProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  canSetCollection: boolean;
}

export function DestinationFields({ workflow, port, canSetCollection }: DestinationFieldsProps) {
  const { form, problems, rules, change } = workflow;
  const { t } = useLanguage();
  const kindId = useId();
  const areaList = useId();
  return (
    <div className={styles.fields}>
      <datalist id={areaList}>
        {rules.areas?.map((area) => (
          <option key={area} value={area} />
        ))}
      </datalist>
      <CollectionAddressFields
        workflow={workflow}
        port={port}
        canSet={canSetCollection}
        areaList={areaList}
      />
      <HandOverFields workflow={workflow} port={port} />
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
        <DoorFields workflow={workflow} areaList={areaList} />
      ) : (
        <PlacePicker
          key={form.kind}
          port={port}
          kind={form.kind}
          areaLabel="book.place.area"
          chosen={form.place}
          problem={problems.place}
          isTooBig={({ limit }) => placeProblems(form, limit).length > 0}
          onPick={(place) => change({ place })}
        />
      )}
    </div>
  );
}
