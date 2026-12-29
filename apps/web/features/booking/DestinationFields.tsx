"use client";

import { Input, Radio } from "antd";
import { useId } from "react";

import { Choice } from "../../components/Choice";
import { Field } from "../../components/Field";
import { ProblemText } from "../../components/ProblemText";
import { LONGEST } from "../../lib/format/limits";
import { holdsPhone } from "../../lib/format/phonesInText";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { CollectionAddressFields } from "./CollectionAddressFields";
import { placeProblems, sizeOf } from "./model";
import { optionClass } from "./optionClass";
import { PlacePicker } from "./PlacePicker";
import type { BookingPort } from "./port";
import { RemovedAmount } from "./RemovedAmount";
import type { BookingWorkflow } from "./useBooking";

const KINDS = [
  { value: "DOOR", label: "destination.door" },
  { value: "POINT", label: "destination.point" },
  { value: "LOCKER", label: "destination.locker" },
] as const;

const doorFields = [
  { name: "toArea", label: "book.toArea", hint: "book.toArea.hint", longest: 200 },
  { name: "address", label: "book.address", hint: "book.address.hint", longest: LONGEST.address },
  { name: "landmark", label: "book.landmark", hint: undefined, longest: LONGEST.landmark },
] as const;

function DoorFields({ workflow, areaList }: { workflow: BookingWorkflow; areaList: string }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  return doorFields.map(({ name, label, hint, longest }) => {
    const problem = problems[name];
    return (
      <Field
        key={name}
        label={t(label)}
        hint={hint && t(hint)}
        problem={problem && t(problem)}
        warning={holdsPhone(form[name]) ? t("field.holdsPhone") : null}
        limit={{ value: form[name], longest }}
      >
        {(control) => (
          <Input
            {...control}
            {...(name === "toArea" ? { list: areaList } : {})}
            autoComplete="off"
            value={form[name]}
            onChange={(event) => change({ [name]: event.target.value })}
          />
        )}
      </Field>
    );
  });
}

interface HandOverFieldsProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  areaList: string;
}

function HandOverFields({ workflow, port, areaList }: HandOverFieldsProps) {
  const { form, problems, rules, online, change } = workflow;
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
        <Radio value={false} className={optionClass(!form.isDroppedOff)}>
          {t("book.handOver.rider")}
        </Radio>
        <Radio
          value={true}
          className={optionClass(form.isDroppedOff)}
          {...(problems.dropOff && !form.isDroppedOff ? { "aria-invalid": true } : {})}
        >
          <span className={styles.optionWords}>
            <span>{t("book.handOver.self")}</span>
            <span className={styles.quiet}>{t("book.handOver.self.hint")}</span>
          </span>
        </Radio>
      </Radio.Group>
      {problems.dropOff && !form.isDroppedOff ? (
        <ProblemText>{t(problems.dropOff)}</ProblemText>
      ) : null}
      {form.isDroppedOff ? (
        <PlacePicker
          port={port}
          kind="POINT"
          areaLabel="book.handOver.area"
          chosen={form.dropOff}
          problem={problems.dropOff}
          isTooBig={() => false}
          showsFit={false}
          rules={rules}
          areaList={areaList}
          online={online}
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
  const { form, problems, rules, online, change } = workflow;
  const { t } = useLanguage();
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
      <HandOverFields workflow={workflow} port={port} areaList={areaList} />
      <div className={styles.fields}>
        <p className={styles.strong} aria-hidden>
          {t("book.kind")}
        </p>
        <p className={styles.quiet}>
          {t(rules.payOnDelivery === false ? "book.payOnDelivery.noTill" : "book.kind.payHint")}
        </p>
        <Choice
          label={t("book.kind")}
          value={form.kind}
          options={KINDS.map(({ value, label }) => ({ value, label: t(label) }))}
          onChange={(kind) => change({ kind, place: null, service: null })}
        />
        <RemovedAmount form={form} rules={rules} />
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
          showsFit={sizeOf(form) !== null}
          isTooBig={({ limit }) => placeProblems(form, limit).length > 0}
          rules={rules}
          areaList={areaList}
          online={online}
          onPick={(place) => change({ place })}
        />
      )}
    </div>
  );
}
