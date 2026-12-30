"use client";

import { ErrorState } from "../components/ErrorState";
import { useNow } from "../lib/clock/ClockProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";

export default function RouteError({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  const { t } = useLanguage();
  const at = useNow();
  return (
    <main>
      <ErrorState
        title={t("error.unexpected.title")}
        body={t("error.unexpected.body")}
        reference={error.digest ?? null}
        at={at}
        onRetry={retry}
      />
    </main>
  );
}
