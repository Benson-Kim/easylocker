"use client";

import { CloseCircleFilled, ReloadOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import { CallSupport } from "./CallSupport";
import { Reference } from "./Reference";
import { StateMessage } from "./StateMessage";

export interface ErrorStateProps {
  title: string;
  body: string;
  reference: string | null;
  at: number;
  onRetry: () => void;
}

export function ErrorState({ title, body, reference, at, onRetry }: ErrorStateProps) {
  const { t } = useLanguage();
  return (
    <StateMessage
      Icon={CloseCircleFilled}
      isFailure
      title={title}
      actions={
        <>
          <Button type="primary" icon={<ReloadOutlined aria-hidden />} onClick={onRetry}>
            {t("action.tryAgain")}
          </Button>
          <CallSupport />
        </>
      }
    >
      <p>{body}</p>
      {reference ? <Reference code={reference} at={at} /> : null}
      <p>{t(reference ? "error.support" : "error.supportNoReference")}</p>
    </StateMessage>
  );
}
