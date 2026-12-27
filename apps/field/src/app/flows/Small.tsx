import { useText } from "../../i18n/translate";
import { OfflineError } from "../../offline/errors";
import { Button, Notice } from "../../ui/basics";
import { Screen } from "../../ui/field";
import { CallSupport } from "../../ui/parts";

export function Loading(props: { readonly title: string }) {
  const { t } = useText();
  return (
    <Screen title={props.title}>
      <Notice tone="neutral" icon="sync" title={t("today.reading")} />
    </Screen>
  );
}

/** The press did not become a record. The same press again writes one, never two. */
export function NotSaved(props: {
  readonly error: unknown;
  readonly onAgain: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const code = props.error instanceof OfflineError ? props.error.code : null;
  const isFull = code === "STORAGE_FULL";
  const isStopped = code === "DEVICE_STOPPED" || code === "LOG_DAMAGED";
  return (
    <Screen
      title={t(isFull ? "store.full" : "store.failed")}
      onBack={props.onBack}
      footer={
        <>
          {!isStopped && <Button icon="again" label={t("again")} onPress={props.onAgain} />}
          <CallSupport kind={isStopped ? "main" : "second"} />
        </>
      }
    >
      <Notice
        tone="failed"
        icon={isFull ? "storage" : "wrong"}
        title={t(isFull ? "store.full" : "store.failed")}
        isAnnounced
      >
        {t(isFull ? "store.full.line" : isStopped ? "check.stopped" : "store.failed.line")}
      </Notice>
    </Screen>
  );
}
