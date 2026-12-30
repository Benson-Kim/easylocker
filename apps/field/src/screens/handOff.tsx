import type { ReactNode } from "react";

import type { PlainKey } from "../i18n/translate";
import { useText } from "../i18n/translate";
import { Button, Card, Check, Notice, Points, Row, Tag, Words } from "../ui/basics";
import { Result, Screen } from "../ui/field";
import { CallSupport, inGroups, useWhen, WhatItMeans } from "../ui/parts";
import { Square } from "../ui/square";
import type { KnownParcel } from "../server/fetchCodes";
import { MOST_ON_A_TICKET } from "../work/ticket";
import { ending } from "./handover";
import { lookOf } from "../ui/answers";
import type { RecordState } from "../work/recordState";

/** Who holds this phone. The other side of every hand-off here is the other one. */
export type Side = "RIDER" | "SHOP";

/** What the camera saw last, when it was not simply the next parcel. */
export type Odd =
  | { readonly kind: "ALREADY" | "NOT_OFFERED" | "UNKNOWN"; readonly number: string }
  | { readonly kind: "ELSEWHERE"; readonly number: string; readonly place: string }
  | { readonly kind: "NOT_SQUARE" | "TAKEN_SQUARE" | "OWN_SQUARE" | "SAME_KIND" | "WRONG_SQUARE" };

export function OddOne(props: { readonly odd: Odd }) {
  const { t } = useText();
  const { odd } = props;
  const say = (title: string, line?: string) => (
    <Notice tone="attention" icon="attention" title={title} isAnnounced>
      {line}
    </Notice>
  );
  switch (odd.kind) {
    case "ALREADY":
      return say(t("take.already"), t("take.already.line", { ending: ending(odd.number) }));
    case "NOT_OFFERED":
      return say(t("take.notOffered"), t("take.notOffered.line", { ending: ending(odd.number) }));
    case "UNKNOWN":
      return say(t("take.unknown", { ending: ending(odd.number) }), t("take.unknown.line"));
    case "ELSEWHERE":
      return say(
        t("take.elsewhere"),
        t("take.elsewhere.line", { ending: ending(odd.number), place: odd.place }),
      );
    case "TAKEN_SQUARE":
      return say(t("take.takenSquare"), t("take.takenSquare.line"));
    case "SAME_KIND":
      return say(t("take.sameKind"), t("take.sameKind.line"));
    case "WRONG_SQUARE":
      return say(t("pass.wrongSquare"), t("pass.wrongSquare.line"));
    case "OWN_SQUARE":
      return say(t("take.ownSquare"));
    case "NOT_SQUARE":
      return say(t("take.notSquare"));
  }
}

/** What they offer, and what is in my hand so far. */
export function Offered(props: {
  readonly from: string;
  readonly parcels: readonly KnownParcel[];
  readonly scanned: ReadonlySet<string>;
}) {
  const { t } = useText();
  const { parcels, scanned } = props;
  return (
    <Card title={t("take.from", { name: props.from })}>
      <Words>{t("take.scanned", { n: scanned.size, of: parcels.length })}</Words>
      {parcels.map(({ parcelId, trackingNumber }) => (
        <Points
          key={parcelId}
          icon={scanned.has(parcelId) ? "right" : "dash"}
          items={[
            `${inGroups(trackingNumber)}. ${t(scanned.has(parcelId) ? "take.isScanned" : "take.notYet")}`,
          ]}
        />
      ))}
    </Card>
  );
}

export function TakeOneOff(props: {
  readonly from: string;
  readonly parcels: readonly KnownParcel[];
  readonly onOff: (parcel: KnownParcel) => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  return (
    <Screen title={t("take.title")} onBack={props.onBack} footer={<CallSupport />}>
      <Words kind="heading" isHeading>
        {t("take.off.which")}
      </Words>
      {props.parcels.map((parcel) => (
        <Row
          key={parcel.parcelId}
          icon="box"
          title={inGroups(parcel.trackingNumber)}
          onPress={() => props.onOff(parcel)}
        />
      ))}
      <Words>{t("take.off.line", { name: props.from })}</Words>
      <Notice tone="attention" icon="attention" title={t("take.off.damaged")} />
    </Screen>
  );
}

/** Someone met before can be named without their phone. Nobody can type in a stranger. */
export function WhoIsIt(props: {
  readonly title: string;
  readonly heading: PlainKey;
  readonly line: PlainKey;
  readonly met: readonly { readonly id: string; readonly name: string }[];
  readonly onPick: (id: string) => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  return (
    <Screen title={props.title} onBack={props.onBack} footer={<CallSupport />}>
      <Words kind="heading" isHeading>
        {t(props.heading)}
      </Words>
      <Words>{t(props.line)}</Words>
      {props.met.length === 0 && (
        <Notice tone="attention" icon="write" title={t("take.who.none")} />
      )}
      {props.met.map(({ id, name }) => (
        <Row key={id} icon="person" title={name} onPress={() => props.onPick(id)} />
      ))}
    </Screen>
  );
}

export function TookThem(props: {
  readonly side: Side;
  readonly from: string;
  readonly parcels: readonly KnownParcel[];
  readonly square: string;
  readonly answer: RecordState;
  readonly footer: ReactNode;
  readonly children?: ReactNode;
}) {
  const { t, count } = useText();
  const { parcels } = props;
  return (
    <Screen title={t("take.title")} footer={props.footer}>
      <Result
        {...lookOf(props.answer)}
        title={count("take.done", parcels.length)}
        line={t("take.from", { name: props.from })}
        answer={props.answer}
      />
      <WhatItMeans
        answer={props.answer}
        done={`take.done.${props.side}`}
        saved={`take.saved.${props.side}`}
      />
      {props.children}
      <Card title={t("take.show")}>
        <Square text={props.square} label={t("take.show")} />
        <Words>{t("take.show.line")}</Words>
        <Words>{parcels.map(({ trackingNumber }) => ending(trackingNumber)).join(", ")}</Words>
      </Card>
    </Screen>
  );
}

export interface ToPass extends KnownParcel {
  readonly line: string | null;
}

export function ChooseToPass(props: {
  readonly side: Side;
  readonly parcels: readonly ToPass[];
  readonly chosen: ReadonlySet<string>;
  readonly odd: ReactNode;
  readonly onChange: (parcelId: string, isOn: boolean) => void;
  readonly onScan: () => void;
  readonly onNext: () => void;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const { parcels, chosen } = props;
  const title = t(`pass.title.${props.side}`);
  if (parcels.length === 0) {
    return (
      <Screen
        title={title}
        onBack={props.onBack}
        footer={<Button label={t("ok")} onPress={props.onBack} />}
      >
        {props.odd}
        <Notice tone="neutral" icon="info" title={t("pass.none")}>
          {t("pass.none.line")}
        </Notice>
      </Screen>
    );
  }
  return (
    <Screen
      title={title}
      onBack={props.onBack}
      footer={
        <>
          <Button
            icon="scan"
            label={count("pass.square", chosen.size)}
            isDisabled={chosen.size === 0}
            onPress={props.onNext}
          />
          <Button kind="second" icon="scan" label={t("pass.scan")} onPress={props.onScan} />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("pass.which")}
      </Words>
      <Words>{t("pass.which.line", { n: MOST_ON_A_TICKET })}</Words>
      {props.odd}
      {parcels.map(({ parcelId, trackingNumber, line }) => (
        <Check
          key={parcelId}
          label={[inGroups(trackingNumber), line].filter(Boolean).join(". ")}
          isOn={chosen.has(parcelId)}
          onChange={(isOn) => props.onChange(parcelId, isOn)}
        />
      ))}
    </Screen>
  );
}

/** A parcel that a customer waits for. The server cannot tell this phone yet who comes for what. */
export function SomeoneWaits(props: {
  readonly number: string;
  readonly onGive: () => void;
  readonly onLeave: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("pass.title.SHOP")}
      onBack={props.onLeave}
      footer={
        <>
          <Button label={t("pass.waits.no")} onPress={props.onLeave} />
          <Button kind="second" label={t("pass.waits.yes")} onPress={props.onGive} />
        </>
      }
    >
      <Result
        tone="attention"
        icon="person"
        title={t("pass.waits")}
        line={t("pass.waits.line", { ending: ending(props.number) })}
      />
    </Screen>
  );
}

export function ShowSquare(props: {
  readonly side: Side;
  readonly square: string;
  readonly parcels: readonly KnownParcel[];
  readonly onScanTheirs: () => void;
  readonly onPhoneOff: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t(`pass.title.${props.side}`)}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="scan" label={t("pass.scanTheirs")} onPress={props.onScanTheirs} />
          <Button kind="link" label={t("pass.phoneOff")} onPress={props.onPhoneOff} />
        </>
      }
    >
      <Words kind="heading" isHeading isCentred>
        {t("pass.show")}
      </Words>
      <Square text={props.square} label={t("pass.show")} />
      <Words isCentred>
        {props.parcels.map(({ trackingNumber }) => ending(trackingNumber)).join(", ")}
      </Words>
      <Words>{t("pass.show.line")}</Words>
      <Tag tone="neutral" icon="info" label={t("pass.nothingYet")} />
    </Screen>
  );
}

export function PassedOn(props: {
  readonly side: Side;
  readonly to: string;
  readonly given: number;
  readonly left: number;
  readonly atMs: number;
  /** The other phone showed its square. It says that they have it, and the server still decides. */
  readonly isSaidByBoth: boolean;
  readonly answer: RecordState;
  readonly onDone: () => void;
}) {
  const { t, count } = useText();
  const when = useWhen();
  const { to, isSaidByBoth } = props;
  return (
    <Screen
      title={t(`pass.title.${props.side}`)}
      footer={<Button label={t("done")} onPress={props.onDone} />}
    >
      <Result
        tone={isSaidByBoth ? "attention" : "unknown"}
        icon={isSaidByBoth ? "swap" : "question"}
        title={isSaidByBoth ? t("pass.given", { name: to }) : t("pass.given.open")}
        line={t("pass.given.line", { n: props.given, time: when(props.atMs) })}
        answer={props.answer}
      />
      <Words>{isSaidByBoth ? t("pass.given.both") : t("pass.given.open.line", { name: to })}</Words>
      {props.left > 0 && (
        <Notice tone="attention" icon="box" title={count("pass.left", props.left)} />
      )}
    </Screen>
  );
}
