"use client";

import { DownOutlined, UpOutlined } from "@ant-design/icons";
import { Button, Checkbox, Input, Radio } from "antd";
import { useId, useState } from "react";

import { Field } from "../../components/Field";
import { ProblemText } from "../../components/ProblemText";
import { formatSides, formatWeight, sizeWords, weightWords } from "../../lib/format/parcel";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import {
  HEAVIEST_PARCEL_KG,
  SIZE_PRESETS,
  type SizePresetId,
  WEIGHT_BANDS_KG,
} from "../../lib/parcelSizes";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./Booking.module.css";
import {
  type BookingForm,
  emptyForm,
  hasTypedSize,
  hasTypedWeight,
  sidesOf,
  sizeOf,
} from "./model";
import { optionClass } from "./optionClass";
import { RefusedGoodsFields } from "./RefusedGoodsFields";
import type { BookingWorkflow } from "./useBooking";

const measures = [
  { name: "lengthCm", label: "book.length" },
  { name: "widthCm", label: "book.width" },
  { name: "heightCm", label: "book.height" },
  { name: "weightKg", label: "book.weight" },
] as const;

/** Asked by the choices above the fields, so said there and not beside an empty field. */
const OPEN_QUESTIONS: readonly MessageKey[] = ["book.problem.size", "book.problem.weightNeeded"];

interface OptionsProps {
  title: string;
  /** How to answer, under the question. */
  advice?: string;
  hint?: string;
  problem: string | undefined;
  options: readonly { value: string; name: string; more: readonly string[] }[];
  chosen: string | null;
  isPaired?: boolean;
  onChoose: (value: string) => void;
}

function Options({
  title,
  advice,
  hint,
  problem,
  options,
  chosen,
  isPaired = false,
  onChoose,
}: OptionsProps) {
  const titleId = useId();
  const adviceId = useId();
  const aboutId = useId();
  return (
    <div className={styles.fields}>
      <p id={titleId} className={styles.strong}>
        {title}
      </p>
      {advice ? (
        <p id={adviceId} className={styles.quiet}>
          {advice}
        </p>
      ) : null}
      <Radio.Group
        className={`${styles.sizes} ${isPaired ? styles.bands : ""}`}
        aria-labelledby={titleId}
        aria-describedby={advice ? `${adviceId} ${aboutId}` : aboutId}
        value={chosen}
        onChange={(event) => onChoose(event.target.value as string)}
      >
        {options.map(({ value, name, more }) => (
          <Radio
            key={value}
            value={value}
            className={optionClass(value === chosen)}
            {...(problem ? { "aria-invalid": true } : {})}
          >
            <span className={styles.optionWords}>
              <span className={styles.strong}>{name}</span>
              {more.map((line) => (
                <span key={line} className={styles.quiet}>
                  {line}
                </span>
              ))}
            </span>
          </Radio>
        ))}
      </Radio.Group>
      <div id={aboutId}>
        {problem ? <ProblemText>{problem}</ProblemText> : null}
        {hint ? <p className={styles.quiet}>{hint}</p> : null}
      </div>
    </div>
  );
}

/** Which of the two ways of answering counts, once there is an answer. */
function Used({ form }: { form: BookingForm }) {
  const { t } = useLanguage();
  const { sizePreset, weightBand } = form;
  const size = sizeOf({ ...form, weightKg: "1" });
  const weighed = sizeOf({ ...form, ...sidesOf("small") })?.weightG;
  const isSizeTyped = hasTypedSize(form);
  const isWeightTyped = hasTypedWeight(form);
  const sizeLine = size
    ? isSizeTyped
      ? t("book.using.size.typed", { size: formatSides(size) })
      : t("book.using.size.picked", { name: t(`book.preset.${sizePreset ?? "small"}`) })
    : isSizeTyped && sizePreset
      ? t("book.using.size.incomplete", { name: t(`book.preset.${sizePreset}`) })
      : null;
  const weightLine =
    weighed === undefined
      ? null
      : isWeightTyped
        ? t("book.using.weight.typed", { weight: formatWeight(weighed) })
        : weightBand === null
          ? null
          : t("book.using.weight.picked", { weight: formatWeight(weighed) });
  return (
    <div role="status">
      {sizeLine ? <p>{sizeLine}</p> : null}
      {weightLine ? <p>{weightLine}</p> : null}
    </div>
  );
}

function SizeFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const exactId = useId();
  const [asked, setAsked] = useState<boolean | null>(null);
  const isSizeTyped = hasTypedSize(form);
  const isWeightTyped = hasTypedWeight(form);
  // One that is not used is not shown as chosen either.
  const preset = isSizeTyped ? null : form.sizePreset;
  const band = isWeightTyped ? null : form.weightBand;
  const wordsFor = (name: (typeof measures)[number]["name"]) => {
    const problem = problems[name];
    return problem && t(problem, { limit: formatWeight(HEAVIEST_PARCEL_KG * 1000) });
  };
  const isOpenQuestion = (name: (typeof measures)[number]["name"]) =>
    OPEN_QUESTIONS.some((question) => question === problems[name]);
  const isWrong = measures.some(({ name }) => problems[name] && !isOpenQuestion(name));
  const isOpen = isWrong || (asked ?? (isWide || isSizeTyped || isWeightTyped));
  return (
    <>
      <Options
        title={t("book.preset")}
        problem={isOpenQuestion("lengthCm") ? wordsFor("lengthCm") : undefined}
        chosen={preset}
        options={SIZE_PRESETS.map(({ id }) => {
          const size = sizeOf({ ...emptyForm, ...sidesOf(id), weightKg: "1" });
          return {
            value: id,
            name: t(`book.preset.${id}`),
            more: [size ? sizeWords(size, { t }) : "", t(`book.preset.${id}.like`)],
          };
        })}
        onChoose={(id) =>
          change({ sizePreset: id as SizePresetId, lengthCm: "", widthCm: "", heightCm: "" })
        }
      />
      <Options
        title={t("book.band")}
        isPaired
        advice={t("book.band.between")}
        hint={t("book.band.hint")}
        problem={isOpenQuestion("weightKg") ? wordsFor("weightKg") : undefined}
        chosen={band === null ? null : String(band)}
        options={WEIGHT_BANDS_KG.map((top) => ({
          value: String(top),
          name: weightWords(top * 1000, { t }),
          more: [t(`book.band.${top}.like`)],
        }))}
        onChoose={(top) => change({ weightBand: Number(top), weightKg: "" })}
      />
      <div>
        <Button
          type="link"
          className={styles.change ?? ""}
          icon={isOpen ? <UpOutlined aria-hidden /> : <DownOutlined aria-hidden />}
          aria-expanded={isOpen}
          aria-controls={exactId}
          onClick={() => setAsked(!isOpen)}
        >
          {t("book.exact")}
        </Button>
        <div id={exactId} hidden={!isOpen} className={styles.sides}>
          {measures.map(({ name, label }) => (
            <Field
              key={name}
              label={t(label)}
              problem={isOpenQuestion(name) ? undefined : wordsFor(name)}
            >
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
          ))}
        </div>
      </div>
      <Used form={form} />
    </>
  );
}

export function ParcelFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const ruleProblemId = useId();
  const discreetId = useId();
  return (
    <div className={styles.fields}>
      <SizeFields workflow={workflow} />
      <Field
        label={t("book.contents")}
        problem={problems.contents && t(problems.contents)}
        limit={{ value: form.contents, longest: LONGEST.contents }}
      >
        {(control) => (
          <Input
            {...control}
            value={form.contents}
            onChange={(event) => change({ contents: event.target.value })}
          />
        )}
      </Field>
      <div>
        <Checkbox
          checked={form.isDiscreet}
          onChange={(event) => change({ isDiscreet: event.target.checked })}
          aria-describedby={discreetId}
        >
          {t("book.discreet")}
        </Checkbox>
        <div id={discreetId} className={styles.quiet}>
          <p>{t("book.discreet.hint")}</p>
          {form.isDiscreet ? <p>{t("book.discreet.who")}</p> : null}
        </div>
      </div>
      <Field
        label={t("book.declaredValue")}
        hint={t("book.declaredValue.hint")}
        problem={problems.declaredValue && t(problems.declaredValue)}
      >
        {(control) => (
          <Input
            {...control}
            inputMode="decimal"
            maxLength={24}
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
          <ProblemText id={ruleProblemId}>{t(problems.acceptsRule)}</ProblemText>
        ) : null}
      </div>
    </div>
  );
}
