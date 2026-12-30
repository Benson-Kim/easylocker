import { parseTrackingNumber } from "@easylocker/rules";
import { type ReactNode, useState } from "react";
import { View } from "react-native";

import { useText } from "../i18n/translate";
import { color, radius, space } from "../theme/tokens";
import { Button, Card, Facts, Notice, Pair, Points, useIsTight, Words } from "../ui/basics";
import { BigFact, DigitPad, Result, Say, sayIn, Screen } from "../ui/field";
import { CallSupport, inGroups } from "../ui/parts";
import { type Delivery, ending, firstName } from "./handover";

export type CameraState = "LOOKING" | "DARK" | "BLOCKED" | "BROKEN" | "ASK";

const LENGTH = 13;

export function ScanLabel(props: {
  readonly title: string;
  readonly step?: string | null;
  readonly camera: CameraState;
  /** The live picture. Null in tests and in the preview. */
  readonly view: ReactNode;
  readonly isLit: boolean;
  readonly prompt?: string;
  readonly children?: ReactNode;
  readonly footer?: ReactNode;
  readonly onLight: () => void;
  readonly onType: () => void;
  readonly onAllow: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { camera } = props;
  const isBlocked = camera === "BLOCKED" || camera === "BROKEN" || camera === "ASK";
  return (
    <Screen
      title={props.title}
      step={props.step ?? null}
      onBack={props.onBack}
      footer={props.footer}
    >
      {isBlocked ? (
        <>
          <Notice
            tone="attention"
            icon="camera"
            title={t(
              camera === "BROKEN"
                ? "camera.broken"
                : camera === "ASK"
                  ? "camera.ask"
                  : "camera.blocked",
            )}
          >
            {t(
              camera === "BROKEN"
                ? "camera.broken.line"
                : camera === "ASK"
                  ? "camera.ask.line"
                  : "camera.blocked.line",
            )}
          </Notice>
          {camera !== "BROKEN" && (
            <Button
              icon={camera === "ASK" ? "camera" : "settings"}
              label={t(camera === "ASK" ? "camera.allow" : "settings.open")}
              onPress={props.onAllow}
            />
          )}
          <Button kind="second" icon="write" label={t("scan.type")} onPress={props.onType} />
        </>
      ) : (
        <>
          <View
            style={{
              height: 220,
              borderRadius: radius.card,
              overflow: "hidden",
              backgroundColor: color.camera,
            }}
          >
            {props.view}
            <View
              pointerEvents="none"
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                bottom: 0,
                padding: space.sm,
                backgroundColor: color.camera,
              }}
            >
              <Words kind="strong" tint={color.onDark} isCentred>
                {camera === "DARK" ? t("scan.dark") : (props.prompt ?? t("scan.point"))}
              </Words>
            </View>
          </View>
          <Pair>
            <Button kind="second" icon="write" label={t("scan.type")} onPress={props.onType} />
            <Button
              kind="second"
              icon="light"
              label={t(props.isLit ? "scan.lightOff" : "scan.light")}
              onPress={props.onLight}
            />
          </Pair>
          {props.children ?? <Words>{t("scan.noButton")}</Words>}
        </>
      )}
    </Screen>
  );
}

export function TypeNumber(props: {
  readonly start?: string;
  readonly onFound: (trackingNumber: string) => unknown;
  readonly onScan: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [typed, setTyped] = useState(props.start ?? "");
  const isFull = typed.length === LENGTH;
  const number = isFull ? parseTrackingNumber(typed) : null;
  const isWrong = isFull && number === null;
  const isTight = useIsTight();
  const again = <Button kind="link" icon="scan" label={t("scan.again")} onPress={props.onScan} />;
  const shown = typed.padEnd(LENGTH, "_");
  return (
    <Screen
      title={t("scan.type")}
      onBack={props.onBack}
      pad={
        <DigitPad
          length={LENGTH}
          value={typed}
          onChange={setTyped}
          isBad={isWrong}
          shown={`${shown.slice(0, 4)} ${shown.slice(4, 8)} ${shown.slice(8)}`}
        />
      }
      footer={
        <>
          <Button
            icon="search"
            label={t("type.find")}
            isDisabled={number === null}
            onPress={() => number && props.onFound(number)}
          />
          {!isTight && again}
        </>
      }
    >
      <Words kind={isTight ? "title" : "heading"} isHeading most={1.4}>
        {t("type.title")}
      </Words>
      {isWrong && (
        <Notice tone="failed" icon="wrong" title={t("type.wrong")} isAnnounced>
          {isTight ? undefined : t("type.wrong.line")}
        </Notice>
      )}
      {isTight && isWrong && <Words>{t("type.wrong.line")}</Words>}
      {isTight && again}
      <Words>{t("type.torn")}</Words>
    </Screen>
  );
}

export function RightParcel(props: {
  readonly delivery: Delivery;
  /** Null when this phone was not told whether the seller sealed it. */
  readonly isSealed: boolean | null;
  readonly mustPay: boolean;
  readonly onNext: () => void;
  readonly onNotOrdered: () => void;
  readonly onDamaged: () => void;
  readonly onBack: () => void;
  readonly children?: ReactNode;
}) {
  const { t } = useText();
  const name = firstName(props.delivery.person) ?? t("door.theBuyer");
  return (
    <Screen
      title={t("door.title")}
      step={t("door.step", { n: 2, of: 5 })}
      onBack={props.onBack}
      footer={
        <>
          <Button
            {...(props.mustPay ? { icon: "wallet" as const } : {})}
            label={props.mustPay ? t("right.pay") : t("right.next", { name })}
            onPress={props.onNext}
          />
          <Pair>
            <Button kind="second" label={t("right.notOrdered")} onPress={props.onNotOrdered} />
            <Button kind="second" label={t("right.damaged")} onPress={props.onDamaged} />
          </Pair>
        </>
      }
    >
      <Notice tone="done" icon="right" title={t("right.title")} isAnnounced />
      <BigFact label={t("scan.ending")} value={ending(props.delivery.number)} />
      {props.children}
      <Notice
        tone={props.isSealed ? "attention" : "neutral"}
        icon={props.isSealed ? "lock" : "eye"}
        title={t(props.isSealed ? "right.sealed" : "right.look")}
      >
        {t(
          props.isSealed
            ? "right.sealed.line"
            : props.isSealed === null
              ? "right.look.unknown"
              : "right.look.line",
        )}
      </Notice>
      <Say to="customer" words={sayIn(props.isSealed ? "right.sealed.say" : "right.look.say")} />
      <Words>{t("right.keep", { name })}</Words>
    </Screen>
  );
}

/** Says that it is another customer's and never whose. */
export function WrongParcel(props: {
  readonly scanned: string;
  readonly wanted: string | null;
  readonly onAgain: () => void;
  readonly onNotInBag: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("door.title")}
      step={t("door.step", { n: 2, of: 5 })}
      footer={
        <>
          <Button icon="scan" label={t("scan.again")} onPress={props.onAgain} />
          <Button
            kind="second"
            icon="search"
            label={t("wrong.notInBag")}
            onPress={props.onNotInBag}
          />
        </>
      }
    >
      <Result
        tone="failed"
        icon="wrong"
        title={t("wrong.title")}
        line={t("wrong.line", { ending: ending(props.scanned) })}
      />
      <BigFact label={t("wrong.lookFor")} value={ending(props.wanted)} />
      <Words>{t("wrong.putBack", { ending: ending(props.scanned) })}</Words>
    </Screen>
  );
}

export function NotMine(props: {
  readonly number: string;
  readonly isInHand: boolean | null;
  readonly onInHand: (isInHand: boolean) => void;
  readonly onDone: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  if (props.isInHand) {
    return (
      <Screen
        title={t("parcel.number")}
        footer={
          <>
            <CallSupport kind="main" />
            <Button kind="second" label={t("done")} onPress={props.onDone} />
          </>
        }
      >
        <Result tone="attention" icon="box" title={t("bag.apart")} line={inGroups(props.number)} />
        <Card>
          <Points isNumbered items={[t("bag.1"), t("bag.2"), t("bag.3")]} />
        </Card>
        <Notice tone="neutral" icon="info" title={t("bag.notSaved")}>
          {t("bag.notSaved.line")}
        </Notice>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("parcel.number")}
      onBack={props.onBack}
      footer={
        <>
          <Button label={t("notMine.yes")} onPress={() => props.onInHand(true)} />
          <Button kind="second" label={t("notMine.no")} onPress={() => props.onInHand(false)} />
        </>
      }
    >
      <Result
        tone="attention"
        icon="question"
        title={t("notMine.title")}
        line={inGroups(props.number)}
      />
      <Words>{t("notMine.line")}</Words>
      <Words kind="strong">{t("notMine.inHand")}</Words>
    </Screen>
  );
}

/** What a scan found, when the parcel is one this phone knows. */
export function KnownParcel(props: {
  readonly delivery: Delivery;
  readonly state: "WITH_ME" | "TO_COLLECT" | "TO_RETURN" | "GIVEN" | "CAME_BACK";
  readonly since: string | null;
  readonly onMain: () => unknown;
  readonly onCouldNot: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { state, delivery } = props;
  const main = {
    WITH_ME: { icon: "right", label: t("known.arrived") },
    TO_COLLECT: { icon: "scan", label: t("known.collect") },
    TO_RETURN: { icon: "turnBack", label: t("known.return") },
    GIVEN: null,
    CAME_BACK: { icon: "shop", label: t("pass.title.RIDER") },
  } as const;
  const action = main[state];
  return (
    <Screen
      title={t("parcel.number")}
      onBack={props.onBack}
      footer={
        action === null ? (
          <Button label={t("done")} onPress={props.onBack} />
        ) : (
          <>
            <Button label={action.label} onPress={props.onMain} />
            {state !== "TO_COLLECT" && state !== "CAME_BACK" && (
              <Button kind="second" label={t("not.title")} onPress={props.onCouldNot} />
            )}
          </>
        )
      }
    >
      <BigFact label={t("scan.ending")} value={ending(delivery.number)} />
      <Card>
        <Facts
          rows={[
            [
              t("parcel.number"),
              delivery.number === null ? t("parcel.unknownNumber") : inGroups(delivery.number),
            ],
            delivery.person === null ? null : [t("given.for"), delivery.person],
            delivery.place === null ? null : [t("job.place"), delivery.place],
            props.since === null ? null : [t("hold.since"), props.since],
          ]}
        />
      </Card>
      <Words>{t(`known.${state}`)}</Words>
    </Screen>
  );
}
