"use client";

import { Checkbox, Input } from "antd";
import { useId } from "react";

import { Field } from "../../components/Field";
import { formatSides, formatWeight } from "../../lib/format/parcel";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { emptyForm, PRESET_IDS, presetOf, presets, sizeOf } from "./model";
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
  const chosen = presetOf(form);
  return (
    <div className={styles.fields}>
      <fieldset className={styles.group}>
        <legend className={styles.legend}>{t("book.preset")}</legend>
        <div className={styles.choices}>
          {PRESET_IDS.map((id) => {
            const size = sizeOf({ ...emptyForm, ...presets[id] });
            return (
              <button
                key={id}
                type="button"
                className={styles.pickButton}
                aria-pressed={id === chosen}
                onClick={() => change(presets[id])}
              >
                <span className={styles.optionWords}>
                  <span className={styles.strong}>{t(`book.preset.${id}`)}</span>
                  {size ? (
                    <span>
                      {t("book.preset.size", {
                        sides: formatSides(size),
                        weight: formatWeight(size.weightG),
                      })}
                    </span>
                  ) : null}
                </span>
              </button>
            );
          })}
        </div>
      </fieldset>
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
