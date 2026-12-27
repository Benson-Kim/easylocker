"use client";

import { Button, Input } from "antd";
import { useId } from "react";

import { Field } from "../../components/Field";
import { ProblemText } from "../../components/ProblemText";
import { WriteProblem } from "../../components/WriteProblem";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import type { BookingPort } from "./port";
import type { BookingWorkflow } from "./useBooking";
import { useCollectionAddress } from "./useCollectionAddress";

const fields = [
  { name: "area", label: "book.collection.area", hint: "book.fromArea.hint", longest: 200 },
  {
    name: "text",
    label: "book.collection.text",
    hint: "book.address.hint",
    longest: LONGEST.address,
  },
  {
    name: "landmark",
    label: "book.collection.landmark",
    hint: undefined,
    longest: LONGEST.landmark,
  },
] as const;

export interface CollectionAddressFieldsProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  /** It sets what every pickup costs, so only an administrator of the seller may. */
  canSet: boolean;
  areaList: string;
}

type Editor = ReturnType<typeof useCollectionAddress>;

function Form({ editor, areaList }: { editor: Editor; areaList: string }) {
  const { t } = useLanguage();
  const { values, problems, isStale, isUnknown, hasFailed, isSaving, change, save, close } = editor;
  return (
    <form
      className={styles.fields}
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        save();
      }}
    >
      {fields.map(({ name, label, hint, longest }) => {
        const problem = problems[name];
        return (
          <Field
            key={name}
            label={t(label)}
            hint={hint && t(hint)}
            problem={problem && t(problem)}
            limit={{ value: values?.[name] ?? "", longest }}
          >
            {(control) => (
              <Input
                {...control}
                {...(name === "area" ? { list: areaList } : {})}
                autoComplete="off"
                disabled={isSaving || isUnknown}
                value={values?.[name] ?? ""}
                onChange={(event) => change({ [name]: event.target.value })}
              />
            )}
          </Field>
        );
      })}
      {isUnknown ? (
        <WriteProblem problem={{ kind: "unknown" }} />
      ) : hasFailed ? (
        <ProblemText>
          {t(isStale ? "book.collection.changed" : "book.collection.notSaved")}
        </ProblemText>
      ) : null}
      <div className={styles.row}>
        <Button htmlType="submit" loading={isSaving}>
          {t(isUnknown ? "parcel.action.checkAgain" : "book.collection.save")}
        </Button>
        <Button disabled={isSaving} onClick={close}>
          {t("book.back")}
        </Button>
      </div>
    </form>
  );
}

export function CollectionAddressFields(props: CollectionAddressFieldsProps) {
  const { workflow, port, canSet, areaList } = props;
  const { form, problems, known, online } = workflow;
  const { collection } = known;
  const { t } = useLanguage();
  const labelId = useId();
  const problemId = useId();
  const editor = useCollectionAddress(workflow, port);
  const isLost = collection === undefined && known.hasFailed && online;
  const words = collection
    ? [collection.area, collection.text, collection.landmark].filter(Boolean).join(", ")
    : collection === null
      ? t(canSet ? "book.collection.none" : "book.collection.noneAskAdmin")
      : !online
        ? form.fromArea || t("book.collection.offline")
        : t(isLost ? "book.collection.failed" : "book.collection.loading");
  const marked = problems.fromArea ? { "aria-invalid": true, "aria-describedby": problemId } : {};
  return (
    <div role="group" aria-labelledby={labelId} className={styles.fields}>
      <p id={labelId} className={styles.strong}>
        {t("book.fromArea")}
      </p>
      {editor.values && editor.isStale === false ? null : <p>{words}</p>}
      {problems.fromArea ? <ProblemText id={problemId}>{t(problems.fromArea)}</ProblemText> : null}
      {editor.values ? <Form editor={editor} areaList={areaList} /> : null}
      {isLost ? (
        <div>
          <Button {...marked} onClick={known.reload}>
            {t("action.tryAgain")}
          </Button>
        </div>
      ) : null}
      {!editor.values && canSet && online && collection !== undefined ? (
        <div>
          <Button {...marked} onClick={editor.open}>
            {t(collection ? "book.collection.change" : "book.collection.set")}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
