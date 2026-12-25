"use client";

import { SearchOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import { Field } from "./Field";
import styles from "./SearchBox.module.css";

export interface SearchBoxProps {
  label: string;
  placeholder: string;
  value: string;
  isDisabled?: boolean;
  onChange: (value: string) => void;
  onFind: () => void;
}

export function SearchBox(props: SearchBoxProps) {
  const { label, placeholder, value, isDisabled = false, onChange, onFind } = props;
  const { t } = useLanguage();
  return (
    <form
      role="search"
      className={styles.search}
      onSubmit={(event) => {
        event.preventDefault();
        onFind();
      }}
    >
      <Field label={label}>
        {(control) => (
          <div className={styles.find}>
            <Input
              {...control}
              type="search"
              maxLength={120}
              disabled={isDisabled}
              placeholder={placeholder}
              value={value}
              onChange={(event) => onChange(event.target.value)}
            />
            <Button
              htmlType="submit"
              disabled={isDisabled}
              aria-label={t("parcels.search.find")}
              icon={<SearchOutlined aria-hidden />}
            />
          </div>
        )}
      </Field>
    </form>
  );
}
