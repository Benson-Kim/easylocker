import { useState } from "react";

import { useText } from "../i18n/translate";
import { Button, Card, Facts, Notice, Points, useIsTight, Words } from "../ui/basics";
import { DigitPad, Field, Reference, Screen } from "../ui/field";
import { CallSupport, Quote, useWhen } from "../ui/parts";
import { Shell } from "../ui/shell";

export type PhoneState =
  | { readonly kind: "READY"; readonly isBad?: boolean }
  | { readonly kind: "NO_NETWORK" }
  | { readonly kind: "WAIT"; readonly untilMs: number }
  | { readonly kind: "BROKEN"; readonly reference: string | null };

export function SignInPhone(props: {
  readonly state: PhoneState;
  readonly start?: string;
  readonly onSend: (phone: string) => unknown;
  /** Null for one more person on a shop's phone: the phone is there, and only a person is new. */
  readonly onPhoneTaken: (() => void) | null;
  readonly onBack?: (() => void) | null;
}) {
  const { t } = useText();
  const when = useWhen();
  const [phone, setPhone] = useState(props.start ?? "");
  const { state } = props;
  if (state.kind === "WAIT") {
    return (
      <Screen
        title={t("app.name")}
        hasSync={false}
        onBack={props.onBack ?? null}
        footer={
          <>
            <Button label={t("again")} icon="again" onPress={() => props.onSend(phone)} />
            <CallSupport kind="link" />
          </>
        }
      >
        <Notice
          tone="attention"
          icon="lock"
          title={t("signIn.wait", { time: when(state.untilMs) })}
        >
          {t("signIn.wait.line")}
        </Notice>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("app.name")}
      hasSync={false}
      onBack={props.onBack ?? null}
      footer={
        <>
          <Button
            label={t(state.kind === "READY" ? "signIn.send" : "again")}
            isDisabled={phone.trim() === ""}
            onPress={() => props.onSend(phone)}
          />
          <CallSupport kind="link" />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("signIn.title")}
      </Words>
      {state.kind === "NO_NETWORK" && (
        <Notice tone="attention" icon="offline" title={t("signIn.noNetwork")} isAnnounced>
          {t("signIn.noNetwork.line")}
        </Notice>
      )}
      {state.kind === "BROKEN" && (
        <>
          <Notice tone="failed" icon="wrong" title={t("signIn.broken")} isAnnounced>
            {t("signIn.broken.line")}
          </Notice>
          <Quote reference={state.reference} />
        </>
      )}
      <Words>{t("signIn.for")}</Words>
      <Field
        label={t("signIn.phone")}
        value={phone}
        onChange={setPhone}
        keyboard="phone-pad"
        hint={t("signIn.phone.hint")}
        problem={state.kind === "READY" && state.isBad ? t("signIn.phone.bad") : null}
      />
      <Words>{t("signIn.sms")}</Words>
      {props.onPhoneTaken && (
        <Button kind="link" label={t("signIn.taken")} onPress={props.onPhoneTaken} />
      )}
    </Screen>
  );
}

export function SignInCode(props: {
  readonly phoneEnding: string;
  readonly state: "TYPING" | "NOT_RIGHT" | "NO_NETWORK";
  readonly start?: string;
  readonly onCode: (code: string) => Promise<unknown>;
  readonly onNewCode: () => unknown;
  readonly onChangePhone: () => void;
}) {
  const { t } = useText();
  const [code, setCode] = useState(props.start ?? "");
  const [isChecking, setChecking] = useState(false);
  const isTight = useIsTight();
  const newCode = (
    <Button kind="link" icon="message" label={t("signIn.newCode")} onPress={props.onNewCode} />
  );
  const check = async () => {
    setChecking(true);
    await props.onCode(code);
    setCode("");
    setChecking(false);
  };
  return (
    <Screen
      title={t("app.name")}
      hasSync={false}
      onBack={props.onChangePhone}
      pad={
        <DigitPad
          length={6}
          value={code}
          onChange={setCode}
          isChecking={isChecking}
          isBad={props.state === "NOT_RIGHT" && code === ""}
        />
      }
      footer={
        <>
          <Button label={t("pad.check")} isDisabled={code.length < 6} onPress={check} />
          {!isTight && newCode}
        </>
      }
    >
      <Words kind={isTight ? "title" : "heading"} isHeading most={1.4}>
        {t("signIn.code")}
      </Words>
      {props.state === "TYPING" && (
        <Words>{t("signIn.code.sent", { ending: props.phoneEnding })}</Words>
      )}
      {props.state === "NOT_RIGHT" && (
        <Notice tone="failed" icon="wrong" title={t("signIn.notRight")} isAnnounced>
          {isTight ? undefined : t("signIn.notRight.line")}
        </Notice>
      )}
      {props.state === "NO_NETWORK" && (
        <Notice tone="attention" icon="offline" title={t("signIn.noNetwork")} isAnnounced>
          {t("signIn.noAnswer")}
        </Notice>
      )}
      {isTight && props.state === "NOT_RIGHT" && <Words>{t("signIn.notRight.line")}</Words>}
      {isTight && newCode}
    </Screen>
  );
}

export function PhoneTaken(props: { readonly onBack: () => void }) {
  const { t } = useText();
  return (
    <Screen
      title={t("taken.title")}
      hasSync={false}
      onBack={props.onBack}
      footer={<CallSupport kind="main" />}
    >
      <Words kind="heading" isHeading>
        {t("taken.heading")}
      </Words>
      <Words>{t("taken.line")}</Words>
      <Card>
        <Points isNumbered items={[t("taken.1"), t("taken.2"), t("taken.3")]} />
      </Card>
      <Notice tone="neutral" icon="info" title={t("taken.records")}>
        {t("taken.records.line")}
      </Notice>
    </Screen>
  );
}

export function TooOld(props: { readonly onUpdate: () => void }) {
  const { t } = useText();
  return (
    <Screen
      title={t("app.name")}
      hasSync={false}
      footer={<Button icon="download" label={t("old.update")} onPress={props.onUpdate} />}
    >
      <Notice tone="attention" icon="download" title={t("old.title")}>
        {t("old.line")}
      </Notice>
      <Words>{t("old.safe")}</Words>
    </Screen>
  );
}

export type PairState =
  | { readonly kind: "READY" }
  | { readonly kind: "NO_NETWORK" }
  | { readonly kind: "FULL" }
  | { readonly kind: "BROKEN"; readonly reference: string | null };

const riderPairing = ["pair.keeps", "pair.signs", "pair.one"] as const;
const shopPairing = ["pair.shop.keeps", "pair.shop.signs", "pair.shop.belongs"] as const;

export function PairPhone(props: {
  readonly state: PairState;
  readonly name: string;
  readonly isShop?: boolean;
  readonly isAgain: boolean;
  readonly onPair: () => unknown;
  readonly onNotThis: () => unknown;
}) {
  const { t } = useText();
  const { state } = props;
  return (
    <Screen
      title={t("app.name")}
      step={props.isAgain ? null : t("start.step", { n: 2 })}
      hasSync={false}
      footer={
        <>
          <Button
            icon="device"
            label={t(state.kind === "READY" ? "pair.use" : "again")}
            onPress={props.onPair}
          />
          <Button kind="second" label={t("pair.not")} onPress={props.onNotThis} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("pair.title")}
      </Words>
      {state.kind === "NO_NETWORK" && (
        <Notice tone="attention" icon="offline" title={t("pair.noNetwork")} isAnnounced>
          {t("pair.noNetwork.line")}
        </Notice>
      )}
      {state.kind === "FULL" && (
        <Notice tone="failed" icon="storage" title={t("store.full")} isAnnounced>
          {t("pair.full.line")}
        </Notice>
      )}
      {state.kind === "BROKEN" && (
        <>
          <Notice tone="failed" icon="wrong" title={t("pair.broken")} isAnnounced />
          <Quote reference={state.reference} />
        </>
      )}
      <Card title={t("pair.means")}>
        <Points items={(props.isShop ? shopPairing : riderPairing).map((key) => t(key))} />
      </Card>
      <Card>
        <Facts rows={[[t("pair.for"), props.name]]} />
      </Card>
      <Notice tone="neutral" icon="info" title={t("pair.other")}>
        {t("pair.other.line")}
      </Notice>
    </Screen>
  );
}

/** A second phone, or one in place of a lost one, works once someone else has agreed. */
export function PairWaits(props: { readonly left: number; readonly onAskAgain: () => unknown }) {
  const { t, count } = useText();
  return (
    <Screen
      title={t("app.name")}
      footer={
        <>
          <Button icon="again" label={t("pairWait.again")} onPress={props.onAskAgain} />
          <CallSupport />
        </>
      }
    >
      <Notice tone="attention" icon="hourglass" title={t("pairWait.title")}>
        {t("pairWait.line")}
      </Notice>
      <Card>
        <Points isNumbered items={[t("pairWait.1"), t("pairWait.2"), t("pairWait.3")]} />
      </Card>
      <Notice tone="neutral" icon="info" title={t("pairWait.old")}>
        {t("pairWait.old.line")}
      </Notice>
      {props.left > 0 && (
        <Notice tone="attention" icon="document" title={count("records.left", props.left)}>
          {t("records.left.waits")}
        </Notice>
      )}
    </Screen>
  );
}

export function KeyLost(props: {
  /** Null when the log is gone as well, so nobody can tell. */
  readonly unsent: number | null;
  readonly onPair: () => unknown;
}) {
  const { t, count } = useText();
  const { unsent } = props;
  return (
    <Screen
      title={t("keyLost.title")}
      hasSync={false}
      footer={
        <>
          <Button icon="device" label={t("keyLost.pair")} onPress={props.onPair} />
          {unsent !== 0 && <CallSupport />}
        </>
      }
    >
      <Notice tone="attention" icon="lock" title={t("keyLost.what")}>
        {t("keyLost.notYou")}
      </Notice>
      {unsent === 0 && <Words>{t("keyLost.nothing")}</Words>}
      {unsent === null && (
        <Notice tone="failed" icon="wrong" title={t("keyLost.gone")}>
          {t("keyLost.gone.line")}
        </Notice>
      )}
      {unsent !== null && unsent > 0 && (
        <Notice tone="attention" icon="document" title={count("keyLost.unsent", unsent)}>
          {t("keyLost.unsent.line")}
        </Notice>
      )}
      <Words>{t("keyLost.approve")}</Words>
      <Words>{t("start.paper")}</Words>
    </Screen>
  );
}

/** Eight characters are enough to find the phone, and say nothing about anyone. */
export function shortDevice(deviceId: string): string {
  const start = deviceId.replaceAll("-", "").slice(0, 8).toUpperCase();
  return `${start.slice(0, 4)} ${start.slice(4)}`;
}

export function StoreLocked(props: { readonly deviceId: string | null }) {
  const { t } = useText();
  return (
    <Screen title={t("locked.title")} hasSync={false} footer={<CallSupport kind="main" />}>
      <Notice tone="failed" icon="stop" title={t("locked.what")}>
        {t("locked.line")}
      </Notice>
      <Card title={t("stop.do")}>
        <Points isNumbered items={[t("stop.keep"), t("stop.call"), t("stop.other")]} />
      </Card>
      {props.deviceId !== null && <PhoneNumberOfDevice deviceId={props.deviceId} />}
    </Screen>
  );
}

export function PhoneNumberOfDevice(props: { readonly deviceId: string }) {
  const { t, times } = useText();
  const at = Shell.use().now();
  return (
    <Reference
      label={t("reference.phone")}
      code={shortDevice(props.deviceId)}
      line={`${times.date(at)}, ${times.clock(at)}`}
    />
  );
}

/** The phone could not say which state it is in, so nothing may be paired or replaced. */
export function CannotTell(props: { readonly onRetry: () => unknown }) {
  const { t } = useText();
  return (
    <Screen
      title={t("app.name")}
      hasSync={false}
      footer={
        <>
          <Button icon="again" label={t("again")} onPress={props.onRetry} />
          <CallSupport kind="link" />
        </>
      }
    >
      <Notice tone="attention" icon="attention" title={t("cannotTell.title")} isAnnounced>
        {t("cannotTell.line")}
      </Notice>
    </Screen>
  );
}

/** The build names no server it may use. It is never shown to a rider with a proper release. */
export function NoServer() {
  const { t } = useText();
  return (
    <Screen title={t("app.name")} hasSync={false}>
      <Notice tone="failed" icon="stop" title={t("noServer.title")}>
        {t("noServer.line")}
      </Notice>
    </Screen>
  );
}

/** Each phone signs for one person, so a second one may not work on it under that name. */
export function PhoneOfAnother(props: { readonly onOther: () => unknown }) {
  const { t } = useText();
  return (
    <Screen
      title={t("app.name")}
      hasSync={false}
      footer={
        <>
          <Button label={t("another.back")} onPress={props.onOther} />
          <CallSupport />
        </>
      }
    >
      <Notice tone="attention" icon="device" title={t("another.title")}>
        {t("another.line")}
      </Notice>
      <Words>{t("another.records")}</Words>
    </Screen>
  );
}
