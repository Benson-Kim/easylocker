"use client";

import { Checkbox, Input, Radio } from "antd";
import { useId } from "react";

import { Field } from "../../components/Field";
import { formatSides, formatWeight } from "../../lib/format/parcel";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { emptyForm, PRESET_IDS, type PresetId, presetOf, presets, sizeOf } from "./model";
import { optionClass } from "./optionClass";
import { RefusedGoodsFields } from "./RefusedGoodsFields";
import type { BookingWorkflow } from "./useBooking";

const measures = [
  { name: "lengthCm", label: "book.length" },
  { name: "widthCm", label: "book.width" },
  { name: "heightCm", label: "book.height" },
  { name: "weightKg", label: "book.weight" },
] as const;

export function ParcelFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const ruleProblemId = useId();
  const presetId = useId();
  const chosen = presetOf(form);
  return (
    <div className={styles.fields}>
      <div className={styles.fields}>
        <p id={presetId} className={styles.strong}>
          {t("book.preset")}
        </p>
        <Radio.Group
          className={styles.sizes ?? ""}
          aria-labelledby={presetId}
          value={chosen}
          onChange={(event) => change(presets[event.target.value as PresetId])}
        >
          {PRESET_IDS.map((id) => {
            const size = sizeOf({ ...emptyForm, ...presets[id] });
            return (
              <Radio key={id} value={id} className={optionClass(id === chosen)}>
                <span className={styles.optionWords}>
                  <span className={styles.strong}>{t(`book.preset.${id}`)}</span>
                  {size ? (
                    <span className={styles.quiet}>
                      {t("book.preset.size", {
                        sides: formatSides(size),
                        weight: formatWeight(size.weightG),
                      })}
                    </span>
                  ) : null}
                </span>
              </Radio>
            );
          })}
        </Radio.Group>
      </div>
      <div className={styles.sides}>
        {measures.map(({ name, label }) => {
          const problem = problems[name];
          return (
            <Field key={name} label={t(label)} problem={problem && t(problem)}>
              {(control) => (
                <Input
                  {...control}
                  inputMode="decimal"
                  maxLength={8}
                  value={form[name]}
                  onChange={(event) => change({ [name]: event.target.value })}
                />
              )}
            </Field>
          );
        })}
      </div>
      <Field label={t("book.contents")} problem={problems.contents && t(problems.contents)}>
        {(control) => (
          <Input
            {...control}
            maxLength={200}
            value={form.contents}
            onChange={(event) => change({ contents: event.target.value })}
          />
        )}
      </Field>
      <Field
        label={t("book.declaredValue")}
        hint={t("book.declaredValue.hint")}
        problem={problems.declaredValue && t(problems.declaredValue)}
      >
        {(control) => (
          <Input
            {...control}
            inputMode="decimal"
            maxLength={16}
            value={form.declaredValue}
            onChange={(event) => change({ declaredValue: event.target.value })}
          />
        )}
      </Field>
      <RefusedGoodsFields workflow={workflow} />
      <div>
        <Checkbox
          checked={form.acceptsRule}
          onChange={(event) => change({ acceptsRule: event.target.checked })}
          {...(problems.acceptsRule
            ? { "aria-invalid": true, "aria-describedby": ruleProblemId }
            : {})}
        >
          {t("book.acceptsRule")}
        </Checkbox>
        {problems.acceptsRule ? (
          <p id={ruleProblemId} role="alert" className={styles.problem}>
            {t(problems.acceptsRule)}
          </p>
        ) : null}
      </div>
    </div>
  );
}
