import { useEffect, useState } from "react";

import { useText } from "../../i18n/translate";
import { isTooEasy, PIN_LENGTH } from "../../shop/pins";
import { Button, Notice, Row, useIsTight, Words } from "../../ui/basics";
import { DigitPad, Screen, useTick } from "../../ui/field";

/** Always there, so that nobody at the counter waits for a number that somebody forgot. */
function GoOn(props: { readonly onPress: () => unknown }) {
  const { t } = useText();
  return <Button kind="link" label={t("pin.goOn")} onPress={props.onPress} />;
}

export type PinState =
  | { readonly kind: "TYPING" }
  | { readonly kind: "WRONG"; readonly triesLeft: number }
  | { readonly kind: "WAIT"; readonly untilMs: number };

export function TypePin(props: {
  readonly name: string;
  /** Whom the number clears the way for, when it is not their own. */
  readonly clearsFor?: string;
  readonly state: PinState;
  readonly nowMs: () => number;
  readonly onPin: (pin: string) => Promise<unknown>;
  readonly onForgot: (() => void) | null;
  readonly onGoOn: (() => unknown) | null;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const { name, state, clearsFor, onForgot, onGoOn } = props;
  const isTight = useIsTight();
  const [pin, setPin] = useState("");
  const [isChecking, setChecking] = useState(false);
  const now = useTick(props.nowMs, 1_000);
  const leftMs = state.kind === "WAIT" ? Math.max(0, state.untilMs - now) : 0;
  const isWaiting = leftMs > 0;
  const hasLittleRoom = isTight && !isWaiting;
  const goOn = onGoOn && <GoOn onPress={onGoOn} />;
  useEffect(() => {
    if (isWaiting) setPin("");
  }, [isWaiting]);
  const check = async () => {
    setChecking(true);
    try {
      await props.onPin(pin);
    } finally {
      setPin("");
      setChecking(false);
    }
  };
  return (
    <Screen
      title={t("duty.title")}
      onBack={props.onBack}
      {...(isWaiting
        ? {}
        : {
            pad: (
              <DigitPad
                length={PIN_LENGTH}
                value={pin}
                onChange={setPin}
                isChecking={isChecking}
                isBad={state.kind === "WRONG" && pin === ""}
              />
            ),
          })}
      footer={
        <>
          {!isWaiting && (
            <Button label={t("pad.check")} isDisabled={pin.length < PIN_LENGTH} onPress={check} />
          )}
          {!hasLittleRoom && goOn}
        </>
      }
    >
      <Words kind={isTight ? "title" : "heading"} isHeading most={1.4}>
        {t("pin.of", { name })}
      </Words>
      {clearsFor !== undefined && <Words>{t("pin.clears", { name: clearsFor })}</Words>}
      {isWaiting && (
        <Notice tone="attention" icon="hourglass" title={t("pin.wait")} isAnnounced>
          {t("pin.wait.line", { time: times.length(leftMs) })}
        </Notice>
      )}
      {state.kind === "WRONG" && (
        <Notice tone="failed" icon="wrong" title={t("pin.wrong")} isAnnounced>
          {t("pin.wrong.line", { n: state.triesLeft })}
        </Notice>
      )}
      {hasLittleRoom && goOn}
      {onForgot && (
        <Button kind="link" icon="question" label={t("pin.forgot")} onPress={onForgot} />
      )}
      {onGoOn && !isTight && <Words>{t("pin.goOn.line")}</Words>}
    </Screen>
  );
}

/** Typed twice, because a slip would lock its owner out. */
export function MakePin(props: {
  readonly name: string;
  readonly onMade: (pin: string) => Promise<unknown>;
  readonly onLater: () => unknown;
}) {
  const { t } = useText();
  const isTight = useIsTight();
  const [pin, setPin] = useState("");
  const [first, setFirst] = useState<string | null>(null);
  const [problem, setProblem] = useState<"EASY" | "NOT_SAME" | null>(null);
  const [isSaving, setSaving] = useState(false);
  const later = <Button kind="link" label={t("pin.later")} onPress={props.onLater} />;
  const next = async () => {
    setPin("");
    if (first === null) {
      setProblem(isTooEasy(pin) ? "EASY" : null);
      return setFirst(isTooEasy(pin) ? null : pin);
    }
    if (first !== pin) {
      setFirst(null);
      return setProblem("NOT_SAME");
    }
    setSaving(true);
    await props.onMade(pin);
  };
  return (
    <Screen
      title={t("pin.make")}
      pad={
        <DigitPad
          length={PIN_LENGTH}
          value={pin}
          onChange={setPin}
          isChecking={isSaving}
          isBad={problem !== null && pin === ""}
        />
      }
      footer={
        <>
          <Button
            label={t(first === null ? "next" : "pin.keep")}
            isDisabled={pin.length < PIN_LENGTH || isSaving}
            onPress={next}
          />
          {!isTight && later}
        </>
      }
    >
      <Words kind={isTight ? "title" : "heading"} isHeading most={1.4}>
        {t(first === null ? "pin.make.first" : "pin.make.again", { name: props.name })}
      </Words>
      {problem !== null && (
        <Notice
          tone="failed"
          icon="wrong"
          title={t(problem === "EASY" ? "pin.easy" : "pin.notSame")}
          isAnnounced
        />
      )}
      {first === null && (
        <Notice tone="attention" icon="attention" title={t("pin.notMpesa")}>
          {isTight ? undefined : t("pin.notMpesa.line")}
        </Notice>
      )}
      {isTight && later}
    </Screen>
  );
}

/** Nobody can be asked to prove who they are without their own phone, so it says how. */
export function NoPin(props: {
  readonly name: string;
  readonly why: "NONE_YET" | "FORGOT";
  readonly isOnline: boolean;
  /** Who set up this phone, when that is somebody else with a number of their own. */
  readonly keeper: string | null;
  readonly onCode: () => void;
  readonly onKeeper: () => void;
  readonly onGoOn: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { name, why, isOnline, keeper } = props;
  return (
    <Screen
      title={t("duty.title")}
      onBack={props.onBack}
      footer={<Button label={t("pin.goOn")} onPress={props.onGoOn} />}
    >
      <Words kind="heading" isHeading>
        {t(why === "FORGOT" ? "pin.forgot.title" : "pin.none", { name })}
      </Words>
      <Words>{t("pin.goOn.line")}</Words>
      {isOnline ? (
        <Row
          icon="message"
          title={t("pin.byCode")}
          line={t("pin.byCode.line")}
          onPress={props.onCode}
        />
      ) : (
        <Notice tone="neutral" icon="offline" title={t("pin.byCode")}>
          {t("pin.byCode.offline")}
        </Notice>
      )}
      {why === "FORGOT" && keeper !== null && (
        <Row
          icon="person"
          title={t("pin.byKeeper", { name: keeper })}
          line={t("pin.byKeeper.line")}
          onPress={props.onKeeper}
        />
      )}
    </Screen>
  );
}
