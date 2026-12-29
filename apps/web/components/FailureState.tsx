"use client";

import {
  ClockCircleOutlined,
  DisconnectOutlined,
  LockOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import { Button } from "antd";

import type { LoadFailure } from "../lib/api/failure";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { roleLabel } from "../lib/navigation/roles";
import { ErrorState } from "./ErrorState";
import { StateMessage } from "./StateMessage";
import { useWaitWords } from "./useWaitWords";

export interface FailureStateProps {
  failure: LoadFailure;
  title: string;
  body: string;
  onRetry: () => void;
}

/** A page that could not be loaded, told apart by what the person can do about it. */
export function FailureState({ failure, title, body, onRetry }: FailureStateProps) {
  const { t } = useLanguage();
  const { isOver, when } = useWaitWords(failure.wait);
  const again = (
    <Button type="primary" icon={<ReloadOutlined aria-hidden />} onClick={onRetry}>
      {t("action.tryAgain")}
    </Button>
  );
  if (failure.wait) {
    const about = failure.wait.isAboutParcels ? "manyParcels" : "tooMany";
    return (
      <StateMessage
        Icon={ClockCircleOutlined}
        title={t(`error.${about}.title`)}
        actions={isOver ? again : null}
      >
        <p>{t(`error.${about}.body`)}</p>
        <p>{when}</p>
      </StateMessage>
    );
  }
  if (failure.kind === "unreachable") {
    return (
      <StateMessage Icon={DisconnectOutlined} title={t("error.unreachable.title")} actions={again}>
        <p>{t("error.unreachable.body")}</p>
      </StateMessage>
    );
  }
  if (failure.kind === "noPermission") {
    return (
      <StateMessage Icon={LockOutlined} title={t("error.noPermission.title")}>
        <p>
          {failure.givenByRole
            ? t("error.noPermission.askRole", { role: t(roleLabel(failure.givenByRole)) })
            : t("error.noPermission.body")}
        </p>
      </StateMessage>
    );
  }
  return (
    <ErrorState
      title={title}
      body={body}
      reference={failure.reference}
      at={failure.at}
      onRetry={onRetry}
    />
  );
}
