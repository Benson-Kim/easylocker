import type { ReactNode } from "react";

import type { Answer } from "../work/answer";
import { type PlainKey, useText } from "../i18n/translate";
import type { RecordState } from "../work/recordState";
import { AsOf, Reference } from "./field";
import { Button, Notice, Words } from "./basics";
import { Shell } from "./shell";

/** A number can be read in groups: 4, 4 and 5. */
export function inGroups(trackingNumber: string): string {
  return trackingNumber.replace(/^(\d{4})(\d{4})(\d{5})$/, "$1 $2 $3");
}

/** The badge on the first pages: the rider's, or the shop's whoever is on duty. */
export const initialsOf = (name: string) =>
  name
    .split(" ")
    .map((part) => part.charAt(0))
    .slice(0, 2)
    .join("");

export function useWhen() {
  const { times } = useText();
  const { now } = Shell.use();
  return (ms: number) => times.said(ms, now());
}

export function CallSupport(props: { readonly kind?: "main" | "second" | "link" }) {
  const { t } = useText();
  const { callSupport, hasSupport } = Shell.use();
  if (!hasSupport) return <Words>{t("support.noNumber")}</Words>;
  return (
    <Button
      kind={props.kind ?? "second"}
      icon="phone"
      label={t("support.call")}
      onPress={callSupport}
    />
  );
}

/** What support is told. When the server gave no reference, the app says so and makes none up. */
export function Quote(props: { readonly reference: string | null; readonly atMs?: number }) {
  const { t, times } = useText();
  const { now } = Shell.use();
  const at = props.atMs ?? now();
  const line = `${times.date(at)}, ${times.clock(at)}`;
  return props.reference === null ? (
    <Notice tone="neutral" icon="info" title={t("reference.none")}>
      {line}
    </Notice>
  ) : (
    <Reference code={props.reference} line={line} />
  );
}

export function AsOfTime(props: { readonly atMs: number }) {
  const { t } = useText();
  const when = useWhen();
  return <AsOf words={t("asOf", { time: when(props.atMs) })} />;
}

/** One look for each way that something from the server can be missing. */
export function Fetched<Value>(props: {
  readonly answer: Answer<Value> | null;
  readonly missing: string;
  readonly onRetry: () => unknown;
  readonly children: (value: Value) => ReactNode;
}) {
  const { t } = useText();
  const { answer, missing, onRetry } = props;
  if (answer === null) return <Notice tone="neutral" icon="sync" title={t("fetch.loading")} />;
  switch (answer.state) {
    case "OK":
      return <>{props.children(answer.value)}</>;
    case "NOT_AVAILABLE":
      return (
        <Notice tone="neutral" icon="info" title={t("fetch.notAvailable")}>
          {missing}
        </Notice>
      );
    case "NO_NETWORK":
      return (
        <Notice tone="attention" icon="offline" title={t("fetch.noNetwork")}>
          {t("fetch.noNetwork.line")}
        </Notice>
      );
    default:
      return (
        <>
          <Notice tone="failed" icon="wrong" title={t("fetch.failed")} isAnnounced>
            {t("fetch.failed.line")}
          </Notice>
          <Quote reference={"reference" in answer ? answer.reference : null} />
          <Button kind="second" icon="again" label={t("again")} onPress={onRetry} />
          <CallSupport kind="link" />
        </>
      );
  }
}

/** What it means that something was done, once the server has said so and not before. */
export function WhatItMeans(props: {
  readonly answer: RecordState;
  readonly done: PlainKey;
  readonly saved: PlainKey;
}) {
  const { t } = useText();
  switch (props.answer) {
    case "REFUSED":
      return <CallSupport />;
    case "CONFIRMED":
      return <Words>{t(props.done)}</Words>;
    case "WAITING":
      return <Words>{t(props.saved)}</Words>;
    case "DECIDED":
      return <Words>{t("state.DECIDED")}</Words>;
    case "SENT":
    case "UNCONFIRMED":
      return <Words>{t("answer.heard")}</Words>;
  }
}
