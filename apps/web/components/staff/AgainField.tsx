"use client";

import { WarningOutlined } from "@ant-design/icons";
import { Input } from "antd";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { Field } from "../Field";
import { Notice } from "../Notice";

export interface AgainFieldProps {
  /** The new value and the one it replaces, as people read them. */
  next: string;
  before: string;
  isMore: boolean;
  value: string;
  isWrong: boolean;
  onChange: (value: string) => void;
}

/** Asks for an unlikely number a second time. Pasting is off, because it repeats a slip. */
export function AgainField(props: AgainFieldProps) {
  const { next, before, isMore, value, isWrong, onChange } = props;
  const { t } = useLanguage();
  return (
    <>
      <Notice
        tone="attention"
        Icon={WarningOutlined}
        title={t(isMore ? "staff.tenfold.more" : "staff.tenfold.less")}
        body={t("staff.tenfold.body", { next, before })}
      />
      <Field
        label={t("staff.tenfold.again", { next })}
        problem={isWrong ? t("staff.tenfold.wrong") : null}
      >
        {(control) => (
          <Input
            {...control}
            inputMode="decimal"
            autoComplete="off"
            value={value}
            onPaste={(event) => event.preventDefault()}
            onChange={(event) => onChange(event.target.value)}
          />
        )}
      </Field>
    </>
  );
}
