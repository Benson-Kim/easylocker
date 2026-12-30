"use client";

import { ClockCircleOutlined, DisconnectOutlined } from "@ant-design/icons";
import { Button } from "antd";

import type { Wait } from "../lib/api/failure";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { Notice } from "./Notice";
import { useWaitWords } from "./useWaitWords";

/** In place of what the server keeps back, because one person opened too many parcels for now. */
export function ManyParcels({ wait, onRetry }: { wait: Wait; onRetry: () => void }) {
  const { t } = useLanguage();
  const { isOver, when } = useWaitWords(wait);
  return (
    <Notice
      tone="attention"
      Icon={ClockCircleOutlined}
      title={t("error.manyParcels.title")}
      body={`${t("error.manyParcels.body")} ${when}`}
      action={isOver ? <Button onClick={onRetry}>{t("action.tryAgain")}</Button> : undefined}
    />
  );
}

export interface RefreshFailedProps {
  title: string;
  body: string;
  /** Set when too many parcels were opened, and it is not the network. */
  wait: Wait | null | undefined;
  onRetry: () => void;
}

/** Above what was read before, when it could not be read again. */
export function RefreshFailed({ title, body, wait, onRetry }: RefreshFailedProps) {
  const { t } = useLanguage();
  if (wait) return <ManyParcels wait={wait} onRetry={onRetry} />;
  return (
    <Notice
      tone="attention"
      Icon={DisconnectOutlined}
      title={title}
      body={body}
      action={<Button onClick={onRetry}>{t("action.tryAgain")}</Button>}
    />
  );
}
