"use client";

import { ErrorState } from "../../components/ErrorState";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";

export interface RouteFailedProps {
  error: Error & { digest?: string };
  retry: () => void;
}

export function RouteFailed({ error, retry }: RouteFailedProps) {
  const { t } = useLanguage();
  return (
    <ErrorState
      title={t("error.unexpected.title")}
      body={t("error.unexpected.body")}
      reference={error.digest ?? null}
      at={useNow()}
      onRetry={retry}
    />
  );
}
