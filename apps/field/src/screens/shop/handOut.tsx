import { useState } from "react";

import { useText } from "../../i18n/translate";
import type { Hold } from "../../shop/holds";
import { TAKE_BACK_MS } from "../../work/takeBack";
import { Button, Card, Choice, Notice, Row, Words } from "../../ui/basics";
import { BigFact, Result, Say, sayIn, Screen } from "../../ui/field";
import { CallSupport, inGroups, Quote, useWhen } from "../../ui/parts";
import type { Collector, ShopProblem } from "../../work/shopPorts";
import { type Delivery, ending } from "../handover";
import { shelfWords } from "./counter";
import { stateLooks } from "../../ui/answers";
import type { RecordState } from "../../work/recordState";

/** On every page where a parcel is first in the hand, because one that was scanned skips the shelf. */
export function WhoElse(props: {
  readonly named: Collector | null | undefined;
  readonly onSomeoneElse: () => void;
}) {
  const { t } = useText();
  return (
    <>
      {props.named && (
        <Notice
          tone="neutral"
          icon="person"
          title={t("out.named.fetch", { name: props.named.name })}
        >
          {t("out.named.fetch.line")}
        </Notice>
      )}
      <Button kind="link" label={t("out.someoneElse")} onPress={props.onSomeoneElse} />
    </>
  );
}

export function FetchIt(props: {
  readonly title?: string;
  readonly delivery: Delivery;
  readonly shelf: string | null;
  readonly pays: boolean;
  readonly named?: Collector | null | undefined;
  readonly isScanned: boolean;
  readonly onScan: () => void;
  readonly onNotFound: () => void;
  readonly onHold: (() => unknown) | null;
  readonly onSomeoneElse: (() => void) | null;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { delivery } = props;
  return (
    <Screen
      title={props.title ?? t("door.title")}
      step={t("door.step", { n: 1, of: 5 })}
      onBack={props.onBack}
      footer={
        <>
          <Button
            icon={props.isScanned ? "right" : "scan"}
            label={t(props.isScanned ? "next" : "door.scan")}
            onPress={props.onScan}
          />
          <Button kind="second" icon="search" label={t("lost.title")} onPress={props.onNotFound} />
          {props.onHold && (
            <Button kind="link" icon="pause" label={t("out.hold")} onPress={props.onHold} />
          )}
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("out.fetch")}
      </Words>
      <BigFact label={t("shelf.word")} value={shelfWords(props.shelf, t)} />
      <BigFact label={t("scan.ending")} value={ending(delivery.number)} />
      {delivery.person !== null && (
        <Words kind="strong" isCentred>
          {t("out.for", { name: delivery.person })}
        </Words>
      )}
      {props.pays && <Notice tone="attention" icon="wallet" title={t("door.payFirst")} />}
      <Words>{t("out.hand")}</Words>
      {props.onSomeoneElse && <WhoElse named={props.named} onSomeoneElse={props.onSomeoneElse} />}
    </Screen>
  );
}

export function SomeoneCollects(props: {
  /** Undefined while the server does not say whether the buyer named anyone. */
  readonly named: Collector | null | undefined;
  /** When the server said so. Given only while it cannot be asked again. */
  readonly saidAtMs?: number | null;
  /** One press says who it is and whether they showed an ID. Neither keeps anybody out. */
  readonly onNamed: (named: Collector, idSeen: boolean) => void;
  readonly onOther: (idSeen: boolean) => void;
  readonly onNoCode: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { named, saidAtMs = null } = props;
  const when = useWhen();
  return (
    <Screen title={t("out.someoneElse")} onBack={props.onBack} footer={<CallSupport />}>
      <Words>{t("out.adult")}</Words>
      <Words>{t("out.askId")}</Words>
      {named && (
        <Notice tone="neutral" icon="person" title={t("out.named", { name: named.name })}>
          <>
            <Words>{t("out.named.line")}</Words>
            <Words>{t("out.named.other")}</Words>
          </>
        </Notice>
      )}
      {named === null && (
        <Notice tone="neutral" icon="info" title={t("out.nobodyNamed")}>
          {t("out.nobodyNamed.line")}
        </Notice>
      )}
      {named !== undefined && saidAtMs !== null && (
        <Words>{t("out.named.old", { time: when(saidAtMs) })}</Words>
      )}
      {named &&
        ([true, false] as const).map((idSeen) => (
          <Row
            key={String(idSeen)}
            icon="person"
            title={t(idSeen ? "out.isNamed.id" : "out.isNamed.noId", { name: named.name })}
            onPress={() => props.onNamed(named, idSeen)}
          />
        ))}
      {([true, false] as const).map((idSeen) => (
        <Row
          key={String(idSeen)}
          icon={idSeen ? "right" : "dash"}
          title={t(idSeen ? "out.another.id" : "out.another.noId")}
          onPress={() => props.onOther(idSeen)}
        />
      ))}
      <Row icon="question" title={t("out.noCode")} onPress={props.onNoCode} />
      <Say to="customer" words={sayIn("out.noCode.say")} />
      {named === undefined && (
        <Notice tone="neutral" icon="info" title={t("out.namedUnknown")}>
          {t("out.namedUnknown.line")}
        </Notice>
      )}
    </Screen>
  );
}

const problems = ["NOT_ORDERED", "EMPTY", "DAMAGED"] as const;

/** After the hand-over. The shop judges nothing: it says what was said, and keeps or leaves it. */
export function WhatIsWrong(props: {
  readonly number: string | null;
  readonly isTooLate: boolean;
  /** Null where the server cannot take such a record yet. */
  readonly onTakeBack: ((what: ShopProblem) => void) | null;
  readonly onTheyKeep: (what: ShopProblem) => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [what, setWhat] = useState<ShopProblem | null>(null);
  const { onTakeBack } = props;
  if (props.isTooLate) {
    return (
      <Screen title={t("after.wrong")} onBack={props.onBack} footer={<CallSupport kind="main" />}>
        <Result tone="attention" icon="hourglass" title={t("after.late")} />
        <Words>{t("after.late.line", { n: TAKE_BACK_MS / 60_000 })}</Words>
        <Say to="customer" words={sayIn("after.kept.say")} />
      </Screen>
    );
  }
  return (
    <Screen
      title={t("after.wrong")}
      step={t("door.parcelEnding", { ending: ending(props.number) })}
      onBack={props.onBack}
      footer={
        <>
          {onTakeBack && (
            <Button
              icon="box"
              label={t("after.takeBack")}
              isDisabled={what === null}
              onPress={() => what && onTakeBack(what)}
            />
          )}
          <Button
            kind="second"
            label={t("after.theyKeep")}
            isDisabled={what === null}
            onPress={() => what && props.onTheyKeep(what)}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("after.what")}
      </Words>
      <Choice
        value={what}
        onChange={setWhat}
        options={problems.map((value) => ({ value, label: t(`after.${value}`) }))}
      />
      {onTakeBack === null ? (
        <Notice tone="attention" icon="phone" title={t("after.cannot")}>
          {t("after.cannot.line")}
        </Notice>
      ) : (
        <Say to="customer" words={sayIn("after.say")} />
      )}
    </Screen>
  );
}

export function AfterProblem(props: {
  readonly number: string | null;
  readonly isBack: boolean;
  /** The number of the case, or null while nobody can open one from here. */
  readonly reference: string | null;
  readonly answer: RecordState;
  readonly onNext: () => void;
}) {
  const { t } = useText();
  const { isBack, reference } = props;
  return (
    <Screen
      title={t("after.wrong")}
      footer={
        <>
          {reference === null && <CallSupport kind="main" />}
          <Button
            kind={reference === null ? "second" : "main"}
            label={t("nextJob")}
            onPress={props.onNext}
          />
        </>
      }
    >
      {isBack && (
        <>
          <Result
            tone={stateLooks[props.answer].tone}
            icon="box"
            title={t("after.back")}
            line={props.number === null ? null : inGroups(props.number)}
            answer={props.answer}
          />
          <Words>{t("after.asItIs")}</Words>
          <Words>{t("after.back.line")}</Words>
        </>
      )}
      {reference === null ? (
        <Notice tone="attention" icon="phone" title={t("after.call")}>
          {t("after.call.line")}
        </Notice>
      ) : (
        <>
          <Notice tone="done" icon="right" title={t("after.case")} />
          <Quote reference={reference} />
        </>
      )}
      <Say to="customer" words={sayIn(reference === null ? "after.kept.say" : "after.case.say")} />
    </Screen>
  );
}

export function GoesBack(props: {
  readonly number: string | null;
  readonly answer: RecordState;
  readonly onNext: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("notWanted.title")}
      footer={<Button label={t("nextJob")} onPress={props.onNext} />}
    >
      <Result
        tone="attention"
        icon="turnBack"
        title={t("notWanted.saved")}
        line={props.number === null ? null : inGroups(props.number)}
        answer={props.answer}
      />
      <Words>{t("notWanted.saved.line")}</Words>
      <Say to="customer" words={sayIn("notWanted.say")} />
    </Screen>
  );
}

export function OnHold(props: {
  readonly holds: readonly (Hold & {
    readonly number: string | null;
    readonly person: string | null;
    readonly shelf: string | null;
  })[];
  readonly onOpen: (parcelId: string) => void;
  readonly onEnd: (parcelId: string) => unknown;
  readonly onNew: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { holds } = props;
  return (
    <Screen
      title={t("holds.title")}
      onBack={props.onBack}
      footer={<Button icon="person" label={t("holds.serve")} onPress={props.onNew} />}
    >
      <Words kind="heading" isHeading>
        {t(holds.length === 0 ? "holds.none" : "holds.tap")}
      </Words>
      {holds.length === 0 && <Words>{t("holds.none.line")}</Words>}
      {holds.map(({ parcelId, why, sinceMs, number, person, shelf }) => (
        <Card key={parcelId}>
          <Row
            icon="person"
            title={person ?? t("door.parcelEnding", { ending: ending(number) })}
            line={t("holds.for", { why: t(`holds.${why}`), time: when(sinceMs) })}
            onPress={() => props.onOpen(parcelId)}
          >
            {person !== null && (
              <Words kind="strong">{t("door.parcelEnding", { ending: ending(number) })}</Words>
            )}
            <Words>
              {t("shelf.word")} {shelfWords(shelf, t)}
            </Words>
          </Row>
          <Button kind="link" label={t("holds.end")} onPress={() => props.onEnd(parcelId)} />
        </Card>
      ))}
    </Screen>
  );
}
