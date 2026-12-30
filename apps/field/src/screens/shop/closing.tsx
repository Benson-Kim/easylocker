import { useState } from "react";

import { useText } from "../../i18n/translate";
import { NO_SHELF } from "../../shop/shelves";
import { Button, Card, Check, Facts, Notice, Pair, Words } from "../../ui/basics";
import { BigFact, DigitPad, Result, Screen } from "../../ui/field";
import { CallSupport, inGroups, useWhen } from "../../ui/parts";
import { ending } from "../handover";
import { shelfWords } from "./counter";

export function CloseStart(props: {
  readonly shelves: number;
  readonly isFull: boolean;
  readonly holds: number;
  readonly unconfirmed: number;
  readonly notSent: number;
  readonly onStart: () => void;
  readonly onOnlyChanged: () => void;
  readonly onHolds: () => void;
  readonly onSend: () => unknown;
  readonly onClose: () => unknown;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const { shelves, isFull, holds, unconfirmed, notSent } = props;
  return (
    <Screen
      title={t("close.title")}
      onBack={props.onBack}
      footer={
        shelves === 0 ? (
          <Button icon="tick" label={t("close.now")} onPress={props.onClose} />
        ) : (
          <>
            <Button label={t("close.start")} onPress={props.onStart} />
            {isFull && (
              <Button kind="second" label={t("close.full.not")} onPress={props.onOnlyChanged} />
            )}
          </>
        )
      }
    >
      <Words kind="heading" isHeading>
        {shelves === 0 ? t("close.none") : isFull ? t("close.full") : count("close.count", shelves)}
      </Words>
      <Words>
        {t(shelves === 0 ? "close.none.line" : isFull ? "close.full.line" : "close.count.line")}
      </Words>
      {(holds > 0 || unconfirmed > 0 || notSent > 0) && (
        <Card title={t("close.open")}>
          {holds > 0 && (
            <Button
              kind="second"
              icon="pause"
              label={count("counter.hold", holds)}
              onPress={props.onHolds}
            />
          )}
          {unconfirmed > 0 && <Words>{count("counter.toRider", unconfirmed)}</Words>}
          {notSent > 0 && (
            <Button
              kind="second"
              icon="sync"
              label={count("battery.send", notSent)}
              onPress={props.onSend}
            />
          )}
        </Card>
      )}
    </Screen>
  );
}

const MOST_DIGITS = 3;

/** Blind: the number on the list is shown to nobody before they have counted. */
export function CountShelf(props: {
  readonly shelf: string;
  readonly at: number;
  readonly of: number;
  readonly isAgain: boolean;
  readonly onCounted: (n: number) => unknown;
  readonly onBack: () => void;
  readonly start?: string;
}) {
  const { t } = useText();
  const [typed, setTyped] = useState(props.start ?? "");
  return (
    <Screen
      title={t("close.title")}
      step={t("close.of", { n: props.at, of: props.of })}
      onBack={props.onBack}
      pad={
        <DigitPad
          length={MOST_DIGITS}
          value={typed}
          onChange={setTyped}
          shown={typed === "" ? "_" : typed}
          how={t("close.shelf")}
        />
      }
      footer={
        <Button
          label={t("next")}
          isDisabled={typed === ""}
          onPress={() => props.onCounted(Number(typed))}
        />
      }
    >
      <Words kind="number" isCentred isHeading>
        {props.shelf === NO_SHELF ? t("close.noShelf") : shelfWords(props.shelf, t)}
      </Words>
      {props.isAgain && (
        <Notice tone="attention" icon="again" title={t("close.again")} isAnnounced>
          {t("close.again.line")}
        </Notice>
      )}
    </Screen>
  );
}

export function WhichAreThere(props: {
  readonly shelf: string;
  readonly parcels: readonly { readonly parcelId: string; readonly number: string | null }[];
  readonly onDone: (missing: readonly string[]) => unknown;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const [seen, setSeen] = useState<ReadonlySet<string>>(new Set());
  const missing = props.parcels.filter(({ parcelId }) => !seen.has(parcelId));
  return (
    <Screen
      title={t("close.title")}
      step={shelfWords(props.shelf, t)}
      onBack={props.onBack}
      footer={
        <Button
          label={
            missing.length === 0 ? t("close.fewer.all") : count("close.fewer.rest", missing.length)
          }
          onPress={() => props.onDone(missing.map(({ parcelId }) => parcelId))}
        />
      }
    >
      <Words kind="heading" isHeading>
        {t("close.fewer")}
      </Words>
      <Words>{t("close.fewer.line")}</Words>
      {props.parcels.map(({ parcelId, number }) => (
        <Check
          key={parcelId}
          label={ending(number)}
          isOn={seen.has(parcelId)}
          onChange={(isOn) => {
            const next = new Set(seen);
            if (isOn) next.add(parcelId);
            else next.delete(parcelId);
            setSeen(next);
          }}
        />
      ))}
    </Screen>
  );
}

export type Extra =
  | { readonly kind: "RIGHT" | "MOVED"; readonly number: string }
  | { readonly kind: "UNKNOWN"; readonly number: string };

export function ExtraFound(props: { readonly extra: Extra }) {
  const { t } = useText();
  const { kind, number } = props.extra;
  const values = { ending: ending(number) };
  if (kind === "UNKNOWN") {
    return (
      <Notice tone="attention" icon="question" title={t("close.more.unknown", values)} isAnnounced>
        <>
          <Words>{inGroups(number)}</Words>
          <Words>{t("close.more.unknown.line")}</Words>
          <CallSupport />
        </>
      </Notice>
    );
  }
  return (
    <Notice
      tone="done"
      icon="right"
      title={t(kind === "RIGHT" ? "close.more.right" : "close.more.moved", values)}
      isAnnounced
    />
  );
}

export function LookForOne(props: {
  readonly shelf: string;
  readonly number: string | null;
  readonly onAnswer: (isThere: boolean) => unknown;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("close.title")}
      footer={
        <Pair>
          <Button label={t("close.look.yes")} onPress={() => props.onAnswer(true)} />
          <Button kind="second" label={t("close.look.no")} onPress={() => props.onAnswer(false)} />
        </Pair>
      }
    >
      <Words kind="heading" isHeading>
        {t("close.look")}
      </Words>
      <BigFact label={t("shelf.word")} value={shelfWords(props.shelf, t)} />
      <BigFact label={t("scan.ending")} value={ending(props.number)} />
      <Words>{t("close.look.line")}</Words>
    </Screen>
  );
}

export function DayClosed(props: {
  readonly atMs: number;
  readonly by: string;
  readonly here: number;
  readonly unconfirmed: number;
  readonly lost: number;
  readonly notSent: number;
  readonly onDone: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const row = (label: string, n: number) => (n === 0 ? null : ([label, String(n)] as const));
  return (
    <Screen title={t("close.title")} footer={<Button label={t("done")} onPress={props.onDone} />}>
      <Result
        tone={props.lost > 0 ? "attention" : "done"}
        icon="right"
        title={t("close.done")}
        line={t("close.done.by", { time: when(props.atMs), name: props.by })}
      />
      <Card>
        <Facts
          rows={[
            [t("close.here"), String(props.here)],
            row(t("close.unconfirmed"), props.unconfirmed),
            row(t("close.lost"), props.lost),
            row(t("close.notSent"), props.notSent),
          ]}
        />
      </Card>
      {props.lost > 0 && (
        <Notice tone="attention" icon="phone" title={t("close.lost.line")}>
          <CallSupport />
        </Notice>
      )}
      <Words>{t("close.charger")}</Words>
    </Screen>
  );
}
