"use client";

import { PlusOutlined } from "@ant-design/icons";
import { Button, Input, Radio } from "antd";
import { useEffect, useId, useRef, useState } from "react";

import { Field } from "../../components/Field";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { formatMoney, type Money } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { topUpAmount, type TopUpProblem } from "./model";
import styles from "./Money.module.css";
import type { TopUpRules } from "./port";

const OTHER = "other";

export interface TopUpProps {
  rules: TopUpRules;
  /** At least this much is needed to go on. */
  needed: Money | null;
  online: boolean;
  onTopUp: (amount: Money) => void;
  startsAsking?: { typed: string } | null;
}

export function TopUp({ rules, needed, online, onTopUp, startsAsking = null }: TopUpProps) {
  const { t } = useLanguage();
  const labelId = useId();
  const usual = rules.suggested.filter(({ minor }) => !needed || minor >= needed.minor);
  const [isAsking, setIsAsking] = useState(startsAsking !== null);
  const [choice, setChoice] = useState<number | typeof OTHER>(
    startsAsking?.typed ? OTHER : (usual[0]?.minor ?? OTHER),
  );
  const [typed, setTyped] = useState(startsAsking?.typed ?? "");
  const [problem, setProblem] = useState<TopUpProblem | null>(null);
  const [corrections, setCorrections] = useState(0);
  const opener = useRef<HTMLButtonElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (corrections > 0) form.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [corrections]);
  const next = () => {
    if (choice !== OTHER) {
      const amount = usual.find(({ minor }) => minor === choice);
      if (amount) onTopUp(amount);
      return;
    }
    const found = topUpAmount(typed, rules);
    if ("amount" in found) return onTopUp(found.amount);
    setProblem(found.problem);
    setCorrections((count) => count + 1);
  };
  const limits = { least: formatMoney(rules.least), most: formatMoney(rules.most) };
  const option = (value: number | typeof OTHER, words: string) => (
    <Radio
      key={value}
      value={value}
      className={`${styles.option} ${value === choice ? styles.chosen : ""}`}
    >
      <span className={styles.strong}>{words}</span>
    </Radio>
  );
  return (
    <>
      <Button
        ref={opener}
        type="primary"
        icon={<PlusOutlined aria-hidden />}
        disabled={!online}
        onClick={() => setIsAsking(true)}
      >
        {t("money.topUp")}
      </Button>
      <ResponsiveDialog
        open={isAsking}
        title={t("money.topUp.title")}
        safeAction={close}
        onClose={() => setIsAsking(false)}
        onClosed={() => opener.current?.focus()}
      >
        <form
          ref={form}
          noValidate
          className={styles.form}
          onSubmit={(event) => {
            event.preventDefault();
            next();
          }}
        >
          <p id={labelId} className={styles.strong}>
            {t("pay.fact.amount")}
          </p>
          <Radio.Group
            className={styles.stack ?? ""}
            aria-labelledby={labelId}
            value={choice}
            onChange={(event) => {
              setChoice(event.target.value as number | typeof OTHER);
              setProblem(null);
            }}
          >
            {usual.map((amount) => option(amount.minor, formatMoney(amount)))}
            {option(OTHER, t("money.topUp.another"))}
          </Radio.Group>
          {choice === OTHER ? (
            <Field
              label={t("money.topUp.typed")}
              hint={t("money.topUp.limits", limits)}
              problem={problem && t(`money.topUp.${problem}`, limits)}
            >
              {(control) => (
                <Input
                  {...control}
                  inputMode="numeric"
                  autoComplete="off"
                  maxLength={12}
                  value={typed}
                  onChange={(event) => {
                    setTyped(event.target.value);
                    setProblem(null);
                  }}
                />
              )}
            </Field>
          ) : null}
          <p className={styles.quiet}>{t("money.topUp.for")}</p>
          <div className={styles.stack}>
            <Button type="primary" htmlType="submit">
              {t("money.topUp.next")}
            </Button>
            <Button ref={close} onClick={() => setIsAsking(false)}>
              {t("action.close")}
            </Button>
          </div>
        </form>
      </ResponsiveDialog>
    </>
  );
}
