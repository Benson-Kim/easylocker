"use client";

import { Button, Checkbox } from "antd";
import { useId } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { ProblemText } from "../../components/ProblemText";
import styles from "./Booking.module.css";
import { currentAnswer } from "./model";
import { nameOfGoods, namesOfGoods, toggled } from "./refusedGoods";
import type { BookingWorkflow } from "./useBooking";

export function RefusedGoodsFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, rules, known, online, change } = workflow;
  const { t } = useLanguage();
  const problemId = useId();
  const { goods } = rules;
  const answer = currentAnswer(form, rules);
  const contains = answer?.contains ?? [];
  const problem =
    contains.length > 0
      ? t("book.refused.goods", { goods: namesOfGoods(contains, t) })
      : problems.refusedGoods && t(problems.refusedGoods);
  const marked = problem ? { "aria-invalid": true, "aria-describedby": problemId } : {};
  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>{t("book.refusedGoods")}</legend>
      {goods ? (
        <div className={styles.choices}>
          {goods.categories.map((category) => (
            <Checkbox
              key={category}
              checked={contains.includes(category)}
              onChange={() => change({ refusedGoods: toggled(answer, goods.version, category) })}
            >
              {nameOfGoods(category, t)}
            </Checkbox>
          ))}
          <Checkbox
            {...marked}
            checked={answer !== null && contains.length === 0}
            onChange={(event) =>
              change({
                refusedGoods: event.target.checked
                  ? { listVersion: goods.version, contains: [] }
                  : null,
              })
            }
          >
            {t("book.refusedGoods.none")}
          </Checkbox>
        </div>
      ) : !online ? (
        <p role="status">{t("book.refusedGoods.offline")}</p>
      ) : known.hasFailed ? (
        <div role="alert" className={styles.fields}>
          <p>{t("book.refusedGoods.failed")}</p>
          <div>
            <Button {...marked} onClick={known.reload}>
              {t("action.tryAgain")}
            </Button>
          </div>
        </div>
      ) : (
        <p role="status">{t("book.refusedGoods.loading")}</p>
      )}
      {problem ? <ProblemText id={problemId}>{problem}</ProblemText> : null}
    </fieldset>
  );
}
