"use client";

import {
  CheckCircleFilled,
  ExclamationCircleFilled,
  FileSearchOutlined,
  LockOutlined,
  RightCircleOutlined,
} from "@ant-design/icons";
import type { ComponentType } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Task, TaskState } from "./model";
import styles from "./SellerHome.module.css";

const looks: Record<
  TaskState,
  { Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>; tone: string }
> = {
  done: { Icon: CheckCircleFilled, tone: styles.done ?? "" },
  waiting: { Icon: FileSearchOutlined, tone: styles.waiting ?? "" },
  toDo: { Icon: RightCircleOutlined, tone: "" },
  notYet: { Icon: LockOutlined, tone: styles.quietText ?? "" },
  needsYou: { Icon: ExclamationCircleFilled, tone: styles.needsYou ?? "" },
};

/** What a new seller has to do, each with how it stands. Only the last waits for the others. */
export function FirstTasks({ tasks }: { tasks: readonly Task[] }) {
  const { t } = useLanguage();
  const main = tasks.find(({ href, state }) => href && state !== "waiting");
  return (
    <ol className={styles.tasks}>
      {tasks.map((task, index) => {
        const { Icon, tone } = looks[task.state];
        return (
          <li key={task.id} className={styles.task}>
            <Icon aria-hidden className={`${styles.taskIcon} ${tone}`} />
            <div className={styles.taskWords}>
              <h2 className={styles.taskTitle}>
                {t("book.numbered", { number: index + 1, title: task.title })}
              </h2>
              <p className={`${styles.taskState} ${tone}`}>{t(`home.taskState.${task.state}`)}</p>
              <p>{task.body}</p>
            </div>
            {task.href ? (
              <ButtonLink type={task === main ? "primary" : "default"} href={task.href}>
                {t(`home.task.${task.id}.open`)}
              </ButtonLink>
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
