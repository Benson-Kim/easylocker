import { type ReactNode, useState } from "react";
import { View } from "react-native";

import { useText } from "../../i18n/translate";
import type { PlaceState, PlaceStatus } from "../../server/places";
import type { Hold } from "../../shop/holds";
import type { NotFound, ShopParcel } from "../../shop/shopDesk";
import { EVIDENCE, OUT, shelfName } from "../../shop/shelves";
import { color, space } from "../../theme/tokens";
import {
  Button,
  Card,
  Facts,
  Notice,
  Points,
  Row,
  Segments,
  Tag,
  useTextScale,
  Words,
} from "../../ui/basics";
import {
  AsOf,
  BigFact,
  CountCard,
  DigitPad,
  Field,
  Result,
  Say,
  sayIn,
  Screen,
} from "../../ui/field";
import type { IconName } from "../../ui/icons";
import { AsOfTime, CallSupport, inGroups, Quote, useWhen } from "../../ui/parts";
import { Shell } from "../../ui/shell";
import type { Answer } from "../../work/answer";
import type { GoesTo, ParcelDetail } from "../../work/shopPorts";
import { meaningOf } from "../../work/words";
import type { Custody } from "../../work/parcelBook";
import { ending } from "../handover";

type Text = ReturnType<typeof useText>["t"];

export const shelfWords = (shelf: string | null, t: Text) =>
  !shelf
    ? t("shelf.none")
    : shelf === EVIDENCE
      ? t("shelf.evidence")
      : shelf === OUT
        ? t("shelf.out")
        : shelf;

const numberWords = (number: string | null, t: Text) =>
  number === null ? t("parcel.unknownNumber") : inGroups(number);

export interface Hours {
  readonly state: "OPEN" | "CLOSED_NOW" | "CLOSED_TODAY";
  /** When it closes, or when it opens next today. */
  readonly at: string | null;
}

export interface ShopTodayProps {
  readonly name: string;
  readonly here: number | null;
  readonly noShelf: number;
  readonly expected: number;
  readonly holds: readonly Hold[];
  readonly late: number;
  readonly lastDay: number;
  readonly unconfirmed: number;
  readonly refused: readonly Custody[];
  /** What the server knows better than this phone. */
  readonly changes?: ReactNode;
  readonly notFound: readonly NotFound[];
  readonly numberOf: (parcelId: string) => string | null;
  readonly place: Answer<PlaceState> | null;
  readonly hours: Hours | null;
  readonly isOnline: boolean;
  readonly isStale: boolean;
  readonly isPaused: boolean;
  readonly isEvening: boolean;
  readonly closedAtMs: number | null;
  readonly onScan: () => void;
  readonly onCustomer: () => void;
  readonly onList: (filter: Filter) => void;
  readonly onHolds: () => void;
  readonly onRefused: (custody: Custody) => void;
  readonly onLookAgain: (parcelId: string) => void;
  readonly onEndDay: () => void;
  readonly onSend: () => unknown;
}

/** What the buyer said is not the seller's answer, so it opens nothing. */
const paysWords = ({ saidPaidAtMs }: ParcelDetail) =>
  saidPaidAtMs ? "list.saysPaid" : "list.pays";

const STOPS: Readonly<Record<PlaceStatus, "counter.stopping" | "counter.fault" | null>> = {
  planned: null,
  active: null,
  offline: null,
  fault: "counter.fault",
  draining: "counter.stopping",
  inactive: "counter.stopping",
  suspended: "counter.stopping",
};

/** Only what the shop has to do now, and the two things it does all day at the bottom. */
/** Where a parcel goes that is not collected here. A place without a name is still another place. */
export function placeWords(t: ReturnType<typeof useText>["t"], { kind, name }: GoesTo): string {
  if (kind === "DOOR") return name === null ? t("goes.door") : t("goes.doorIn", { name });
  if (kind === "SELLER") return name === null ? t("goes.seller") : t("goes.sellerNamed", { name });
  return name ?? t("goes.place");
}

export function ShopToday(props: ShopTodayProps) {
  const { t, count } = useText();
  const when = useWhen();
  const { here, holds, place, hours } = props;
  const state = place?.state === "OK" ? place.value : null;
  const stops = meaningOf(STOPS, state?.status, null);
  const isFirst = here === 0 && props.unconfirmed === 0 && props.expected === 0;
  const end = (
    <Row
      icon="play"
      title={t("counter.evening")}
      line={t("counter.evening.line")}
      onPress={props.onEndDay}
    />
  );
  return (
    <Screen
      title={props.name}
      tab="today"
      footer={
        <>
          <Button icon="person" label={t("counter.customer")} onPress={props.onCustomer} />
          <Button
            kind="second"
            icon="scan"
            label={t("counter.scan")}
            hint={t("counter.scan.what")}
            onPress={props.onScan}
          />
        </>
      }
    >
      {props.changes}
      {props.refused.map((custody) => (
        <Notice key={custody.parcelId} tone="failed" icon="wrong" title={t("today.refused")}>
          <>
            <Words>
              {t("today.refused.line", { ending: ending(props.numberOf(custody.parcelId)) })}
            </Words>
            <Button
              kind="second"
              label={t("today.seeWhy")}
              onPress={() => props.onRefused(custody)}
            />
          </>
        </Notice>
      ))}
      {holds.length > 0 && (
        <Row
          isStrong
          icon="pause"
          title={count("counter.hold", holds.length)}
          onPress={props.onHolds}
        />
      )}
      {props.isPaused && (
        <Notice tone="failed" icon="pause" title={t("today.paused")}>
          <>
            <Words>{t("today.paused.line")}</Words>
            <CallSupport />
          </>
        </Notice>
      )}
      {stops !== null && (
        <Notice tone="attention" icon="stop" title={t(stops)}>
          {t(`${stops}.line`)}
        </Notice>
      )}
      {props.isStale && (
        <Notice tone="attention" icon="attention" title={t("today.old")}>
          <>
            <Words>{t("today.old.line")}</Words>
            <Button kind="second" icon="sync" label={t("records.send")} onPress={props.onSend} />
          </>
        </Notice>
      )}
      {props.isEvening && props.closedAtMs === null && end}
      {props.notFound.map(({ parcelId, atMs }) => (
        <Row
          key={parcelId}
          icon="search"
          title={t("counter.notFound", { ending: ending(props.numberOf(parcelId)) })}
          line={t("counter.notFound.line", { time: when(atMs) })}
          onPress={() => props.onLookAgain(parcelId)}
        />
      ))}
      {here === null ? (
        <Notice tone="neutral" icon="sync" title={t("today.reading")} />
      ) : (
        <CountCard
          count={here}
          title={t("counter.here")}
          line={t("counter.here.line")}
          onPress={() => props.onList("ALL")}
        />
      )}
      {props.noShelf > 0 && (
        <Row
          icon="box"
          title={`${t("list.noShelf")}: ${props.noShelf}`}
          onPress={() => props.onList("NO_SHELF")}
        />
      )}
      {props.lastDay > 0 && (
        <Row
          icon="hourglass"
          title={`${t("list.lastDay")}: ${props.lastDay}`}
          onPress={() => props.onList("LAST_DAY")}
        />
      )}
      {props.late > 0 && (
        <Row
          icon="turnBack"
          title={`${t("list.late")}: ${props.late}`}
          onPress={() => props.onList("LATE")}
        />
      )}
      {props.expected > 0 && <Words>{count("counter.expected", props.expected)}</Words>}
      {props.unconfirmed > 0 && (
        <Notice tone="unknown" icon="question" title={count("counter.toRider", props.unconfirmed)}>
          {t("counter.toRider.line")}
        </Notice>
      )}
      {isFirst && (
        <Card title={t("counter.first")}>
          <Points
            isNumbered
            items={[t("counter.first.1"), t("counter.first.2"), t("counter.first.3")]}
          />
        </Card>
      )}
      {!props.isOnline && (
        <Notice tone="attention" icon="offline" title={t("today.offline")}>
          {t("today.offline.line")}
        </Notice>
      )}
      {hours !== null && <Words>{hoursWords(hours, t)}</Words>}
      {state?.space.most ? <Space space={state.space} /> : null}
      {place?.state === "OK" && <AsOfTime atMs={place.asOfMs} />}
      {props.closedAtMs !== null && (
        <Notice
          tone="done"
          icon="right"
          title={t("counter.closedAt", { time: when(props.closedAtMs) })}
        />
      )}
      {!props.isEvening && !isFirst && props.closedAtMs === null && (
        <Button kind="link" label={t("counter.evening")} onPress={props.onEndDay} />
      )}
    </Screen>
  );
}

const hoursWords = ({ state, at }: Hours, t: Text) =>
  state === "OPEN" && at !== null
    ? t("counter.open", { time: at })
    : state === "CLOSED_NOW" && at !== null
      ? t("counter.opens", { time: at })
      : t("counter.closed");

function Space(props: { readonly space: PlaceState["space"] }) {
  const { t } = useText();
  const { most, used, promised } = props.space;
  if (most === null) return null;
  const free = Math.max(0, most - used - promised);
  return (
    <Notice
      tone={free === 0 ? "attention" : "neutral"}
      icon="shop"
      title={free === 0 ? t("counter.full") : t("counter.free", { n: free })}
    >
      {t("counter.space", { used, most })}
    </Notice>
  );
}

export type Filter = "ALL" | "NO_SHELF" | "LAST_DAY" | "LATE";
const filterWords = {
  ALL: "list.all",
  NO_SHELF: "list.noShelf",
  LAST_DAY: "list.lastDay",
  LATE: "list.late",
} as const;

const PAGE = 20;

export function ParcelTags(props: { readonly parcel: ShopParcel; readonly isLost: boolean }) {
  const { t } = useText();
  const { now } = Shell.use();
  const { detail, goesBack, custody, isKept, mustStay } = props.parcel;
  const stage = stageOf(props.parcel, now());
  return (
    <>
      {props.isLost && <Tag tone="attention" icon="search" label={t("list.lost")} />}
      {mustStay && <Tag tone="attention" icon="stop" label={t("stays.tag")} />}
      {isKept && <Tag tone="attention" icon="lock" label={t("list.evidence")} />}
      {stage !== null && (
        <Tag
          tone="attention"
          icon="hourglass"
          label={t(stage === "LATE" ? "list.late" : "list.lastDay")}
        />
      )}
      {detail?.owes && <Tag tone="attention" icon="wallet" label={t(paysWords(detail))} />}
      {goesBack && <Tag tone="attention" icon="turnBack" label={t("list.back")} />}
      {custody?.takeState === "WAITING" && (
        <Tag tone="attention" icon="upload" label={t("record.waiting")} />
      )}
      {(custody?.takeState === "REFUSED" || custody?.release?.recordState === "REFUSED") && (
        <Tag tone="failed" icon="wrong" label={t("record.refused")} />
      )}
    </>
  );
}

const DAY_MS = 86_400_000;
const NAIROBI_MS = 3 * 3_600_000;
const dayOf = (ms: number) => Math.floor((ms + NAIROBI_MS) / DAY_MS);

/** Null when nobody told this phone the last day, or when it is not close. */
export function stageOf({ detail }: ShopParcel, nowMs: number): "LAST_DAY" | "LATE" | null {
  if (!detail?.lastDayMs) return null;
  const days = dayOf(detail.lastDayMs) - dayOf(nowMs);
  return days < 0 ? "LATE" : days === 0 ? "LAST_DAY" : null;
}

export function ShopList(props: {
  readonly parcels: readonly ShopParcel[];
  readonly filter: Filter;
  readonly lost: ReadonlySet<string>;
  /** Null while the server cannot say it. Then the list is what this phone recorded. */
  readonly asOfMs: number | null;
  readonly onFilter: (filter: Filter) => void;
  readonly onOpen: (parcel: ShopParcel) => void;
  readonly onFind: () => void;
  readonly onScan: () => void;
}) {
  const { t, count } = useText();
  const { now } = Shell.use();
  const when = useWhen();
  const [shown, setShown] = useState(PAGE);
  const { parcels, filter } = props;
  const isIn = (parcel: ShopParcel, which: Filter) =>
    which === "ALL" ||
    (which === "NO_SHELF" ? parcel.shelf === null : stageOf(parcel, now()) === which);
  const list = parcels.filter((parcel) => isIn(parcel, filter));
  const filters = (["ALL", "NO_SHELF", "LAST_DAY", "LATE"] as const).filter(
    (which) => which === "ALL" || which === filter || parcels.some((parcel) => isIn(parcel, which)),
  );
  const scan = <Button icon="scan" label={t("counter.scan")} onPress={props.onScan} />;
  if (parcels.length === 0) {
    return (
      <Screen title={t("tab.parcels")} tab="parcels" footer={scan}>
        <Words kind="heading" isHeading>
          {t("list.none")}
        </Words>
        <Notice tone="done" icon="right" title={t("list.none.line")} />
      </Screen>
    );
  }
  return (
    <Screen title={t("tab.parcels")} tab="parcels" footer={scan}>
      <Words kind="heading" isHeading>
        {count("list.count", parcels.length)}
      </Words>
      {props.asOfMs === null ? (
        <>
          <AsOf words={t("list.fromPhone")} />
          <Words>{t("list.otherPhone")}</Words>
        </>
      ) : (
        <AsOfTime atMs={props.asOfMs} />
      )}
      <Button kind="second" icon="search" label={t("list.find")} onPress={props.onFind} />
      {filters.length > 1 && (
        <Segments
          options={filters.map((value) => ({ value, label: t(filterWords[value]) }))}
          value={filter}
          onChange={props.onFilter}
        />
      )}
      {list.length === 0 && <Words>{t("list.nothing")}</Words>}
      {list.slice(0, shown).map((parcel) => (
        <Row
          key={parcel.parcelId}
          title={numberWords(parcel.number, t)}
          line={[
            parcel.shelf ? `${t("shelf.word")} ${shelfWords(parcel.shelf, t)}` : t("shelf.none"),
            parcel.detail?.person,
          ]
            .filter(Boolean)
            .join(". ")}
          onPress={() => props.onOpen(parcel)}
        >
          {parcel.custody && (
            <Words>{t("list.since", { time: when(parcel.custody.takenAtMs) })}</Words>
          )}
          <ParcelTags parcel={parcel} isLost={props.lost.has(parcel.parcelId)} />
        </Row>
      ))}
      {list.length > shown && (
        <Button
          kind="second"
          label={t("list.more", { n: Math.min(PAGE, list.length - shown) })}
          onPress={() => setShown(shown + PAGE)}
        />
      )}
    </Screen>
  );
}

const ENDING = 5;

/** Five digits find a parcel without network and without anyone saying a name aloud. */
export function FindParcel(props: {
  readonly step?: string;
  readonly parcels: readonly ShopParcel[];
  readonly onFound: (parcel: ShopParcel) => unknown;
  readonly onScan: () => void;
  readonly onBack: () => void;
  readonly start?: string;
}) {
  const { t } = useText();
  const [typed, setTyped] = useState(props.start ?? "");
  const matches =
    typed.length === ENDING ? props.parcels.filter(({ number }) => number?.endsWith(typed)) : [];
  const change = (next: string) => {
    setTyped(next);
    if (next.length < ENDING) return;
    const found = props.parcels.filter(({ number }) => number?.endsWith(next));
    if (found.length === 1 && found[0]) props.onFound(found[0]);
  };
  const isNone = typed.length === ENDING && matches.length === 0;
  return (
    <Screen
      title={t("find.title")}
      step={props.step ?? null}
      onBack={props.onBack}
      pad={
        <DigitPad
          length={ENDING}
          value={typed}
          onChange={change}
          shown={typed.padEnd(ENDING, "_").split("").join(" ")}
          isBad={isNone}
        />
      }
      footer={<Button kind="second" icon="scan" label={t("find.scan")} onPress={props.onScan} />}
    >
      <Words kind="title" isHeading>
        {t("find.digits")}
      </Words>
      {isNone && (
        <Notice tone="attention" icon="search" title={t("find.none")} isAnnounced>
          {t("find.none.line")}
        </Notice>
      )}
      {matches.map((parcel) => (
        <Row
          key={parcel.parcelId}
          title={numberWords(parcel.number, t)}
          line={shelfWords(parcel.shelf, t)}
          onPress={() => props.onFound(parcel)}
        />
      ))}
    </Screen>
  );
}

export interface OneParcelProps {
  readonly parcel: ShopParcel;
  readonly takenBy: string | null;
  readonly isLost: boolean;
  readonly isOnline: boolean;
  readonly onCustomer: () => void;
  readonly onSeller: () => void;
  readonly onTake: () => void;
  readonly onShelf: () => void;
  readonly onLost: () => void;
  readonly onFound: () => unknown;
  readonly onBack: () => void;
}

export function OneParcel(props: OneParcelProps) {
  const { t, times } = useText();
  const when = useWhen();
  const { parcel, isLost } = props;
  const { custody, detail, number, shelf, goesBack, canHandOver } = parcel;
  const frame = (footer: ReactNode, body: ReactNode) => (
    <Screen title={t("parcel.number")} onBack={props.onBack} footer={footer}>
      <BigFact label={t("shelf.word")} value={shelfWords(shelf, t)} />
      <Words kind="strong" isCentred>
        {numberWords(number, t)}
      </Words>
      {body}
      <ParcelTags parcel={parcel} isLost={isLost} />
      <Card>
        <Facts
          rows={[
            detail === null ? null : [t("given.for"), detail.person],
            detail?.contents ? [t("one.contents"), detail.contents] : null,
            custody === null
              ? null
              : [
                  t("one.takenBy"),
                  [when(custody.takenAtMs), props.takenBy].filter(Boolean).join(", "),
                ],
            detail?.lastDayMs ? [t("one.lastDay"), times.date(detail.lastDayMs)] : null,
          ]}
        />
      </Card>
    </Screen>
  );
  if (custody === null) {
    return (
      <Screen
        title={t("parcel.number")}
        onBack={props.onBack}
        footer={
          <>
            <Button icon="box" label={t("one.take")} onPress={props.onTake} />
            <Button kind="second" label={t("ok")} onPress={props.onBack} />
          </>
        }
      >
        <Result
          tone="neutral"
          icon="hourglass"
          title={t("one.expected")}
          line={numberWords(number, t)}
        />
        <Words>{t("one.expected.line")}</Words>
        {detail?.goesTo && <Facts rows={[[t("one.goesTo"), placeWords(t, detail.goesTo)]]} />}
      </Screen>
    );
  }
  if (parcel.isKept) {
    return frame(
      <CallSupport kind="main" />,
      <Notice tone="attention" icon="lock" title={t("list.evidence")}>
        {t("one.evidence.line")}
      </Notice>,
    );
  }
  const others = (
    <>
      <Button
        kind="link"
        label={t(parcel.shelf === null ? "shelf.put" : "shelf.change")}
        onPress={props.onShelf}
      />
      {!isLost && <Button kind="link" label={t("lost.title")} onPress={props.onLost} />}
    </>
  );
  if (isLost) {
    return frame(
      <>
        <Button icon="right" label={t("lost.found")} onPress={props.onFound} />
        <CallSupport />
      </>,
      <Notice tone="attention" icon="search" title={t("list.lost")}>
        {t("lost.kept.line")}
      </Notice>,
    );
  }
  if (goesBack) {
    return frame(
      <>
        <Button icon="turnBack" label={t("one.seller")} onPress={props.onSeller} />
        {others}
      </>,
      <Notice tone="neutral" icon="info" title={t("one.back")} />,
    );
  }
  return frame(
    <>
      <Button icon="person" label={t("one.customer")} onPress={props.onCustomer} />
      {others}
    </>,
    canHandOver ? (
      <Notice tone="done" icon="right" title={t("one.here")} />
    ) : (
      <Notice tone="unknown" icon="question" title={t("one.noCheck")}>
        {t(detail?.owes ? paysWords(detail) : "one.noCheck.line")}
      </Notice>
    ),
  );
}

/** A label that belongs to us, for a parcel that is on no list of this phone. */
export function UnknownHere(props: {
  readonly number: string;
  readonly gone: { readonly to: "customer" | "rider" | "seller"; readonly atMs: number } | null;
  readonly onSquare: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { gone } = props;
  if (gone !== null) {
    return (
      <Screen
        title={t("parcel.number")}
        onBack={props.onBack}
        footer={
          <>
            <Button label={t("ok")} onPress={props.onBack} />
            <CallSupport />
          </>
        }
      >
        <Result
          tone="attention"
          icon="swap"
          title={t("one.gone")}
          line={t("one.gone.line", { kind: t(`one.gone.${gone.to}`), time: when(gone.atMs) })}
        />
        <Words isCentred>{inGroups(props.number)}</Words>
        <Words>{t("one.unknown.shelf")}</Words>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("parcel.number")}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="scan" label={t("pass.scanTheirs")} onPress={props.onSquare} />
          <CallSupport />
        </>
      }
    >
      <Result
        tone="attention"
        icon="question"
        title={t("one.unknown")}
        line={inGroups(props.number)}
      />
      <Words>{t("one.unknown.line")}</Words>
      <Words>{t("one.unknown.shelf")}</Words>
    </Screen>
  );
}

export type LostState =
  | { readonly kind: "LOOK" }
  | { readonly kind: "KEPT" }
  | { readonly kind: "TOLD"; readonly reference: string };

export function CannotFind(props: {
  readonly state: LostState;
  readonly shelf: string | null;
  readonly number: string | null;
  readonly onStill: () => unknown;
  readonly onFound: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { state } = props;
  if (state.kind !== "LOOK") {
    const isTold = state.kind === "TOLD";
    return (
      <Screen
        title={t("lost.title")}
        footer={
          <>
            <CallSupport kind="main" />
            <Button kind="second" label={t("done")} onPress={props.onBack} />
          </>
        }
      >
        <Result
          tone="attention"
          icon="search"
          title={t(isTold ? "lost.told" : "lost.kept")}
          line={numberWords(props.number, t)}
        />
        <Words>{t("lost.kept.line")}</Words>
        {isTold && <Quote reference={state.reference} />}
      </Screen>
    );
  }
  return (
    <Screen
      title={t("lost.title")}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="right" label={t("lost.found")} onPress={props.onFound} />
          <Button kind="second" label={t("lost.still")} onPress={props.onStill} />
        </>
      }
    >
      <Card>
        <Facts
          rows={[
            [t("shelf.word"), shelfWords(props.shelf, t)],
            [t("scan.ending"), ending(props.number)],
          ]}
        />
      </Card>
      <Card title={t("lost.look")}>
        <Points isNumbered items={[t("lost.1"), t("lost.2"), t("lost.3")]} />
      </Card>
      <Say to="customer" words={sayIn("lost.say")} />
    </Screen>
  );
}

/** One press for a shelf in use. A new one is typed once and is there from then on. */
export function ShelfPicker(props: {
  readonly names: readonly string[];
  readonly value: string | null;
  readonly onChange: (shelf: string) => void;
}) {
  const { t } = useText();
  const [isOwn, setOwn] = useState(false);
  const [own, setOwnName] = useState("");
  const isLarge = useTextScale() > 1.3;
  return (
    <View style={{ gap: space.xs }}>
      <Words kind="title" isHeading>
        {t("shelf.where")}
      </Words>
      <View
        accessibilityRole="radiogroup"
        style={{ flexDirection: isLarge ? "column" : "row", flexWrap: "wrap", gap: space.xs }}
      >
        {props.names.map((name) => (
          <Button
            key={name}
            kind={props.value === name && !isOwn ? "main" : "second"}
            {...(props.value === name && !isOwn ? { icon: "tick" as const } : {})}
            label={name}
            style={{ minWidth: 84 }}
            onPress={() => (setOwn(false), props.onChange(name))}
          />
        ))}
        <Button
          kind="second"
          icon="write"
          label={t("shelf.own")}
          onPress={() => (setOwn(true), props.onChange(shelfName(own)))}
        />
      </View>
      {isOwn && (
        <Field
          label={t("shelf.own")}
          hint={t("shelf.own.hint")}
          value={own}
          onChange={(name) => (setOwnName(name), props.onChange(shelfName(name)))}
        />
      )}
    </View>
  );
}

export function PutOnShelf(props: {
  readonly parcels: readonly { readonly parcelId: string; readonly number: string | null }[];
  readonly names: readonly string[];
  readonly onSave: (shelf: string) => unknown;
  readonly onLater: () => void;
}) {
  const { t } = useText();
  const [shelf, setShelf] = useState<string | null>(null);
  return (
    <Screen
      title={t("shelf.put")}
      footer={
        <>
          <Button
            icon="tick"
            label={t(props.parcels.length === 1 ? "shelf.savedOne" : "shelf.saved")}
            isDisabled={!shelf}
            onPress={() => shelf && props.onSave(shelf)}
          />
          <Button kind="second" label={t("shelf.later")} onPress={props.onLater} />
        </>
      }
    >
      {props.parcels.map(({ parcelId, number }) => (
        <Words key={parcelId} kind="number" isCentred>
          {ending(number)}
        </Words>
      ))}
      <ShelfPicker names={props.names} value={shelf} onChange={setShelf} />
      <Words tint={color.textSecondary}>{t("shelf.write")}</Words>
    </Screen>
  );
}

export type ShopItem =
  "duty" | "holds" | "fromSeller" | "hours" | "record" | "whatWeRecord" | "settings" | "paper";

const items: readonly { item: ShopItem; icon: IconName }[] = [
  { item: "duty", icon: "person" },
  { item: "holds", icon: "pause" },
  { item: "fromSeller", icon: "box" },
  { item: "hours", icon: "clock" },
  { item: "record", icon: "document" },
  { item: "whatWeRecord", icon: "eye" },
  { item: "settings", icon: "settings" },
  { item: "paper", icon: "write" },
];

export function ShopMore(props: {
  readonly name: string;
  readonly onOpen: (item: ShopItem) => void;
}) {
  const { t } = useText();
  return (
    <Screen title={props.name} tab="more">
      <Words kind="heading" isHeading>
        {t("more.title")}
      </Words>
      {items.map(({ item, icon }) => (
        <Row key={item} icon={icon} title={t(`more.${item}`)} onPress={() => props.onOpen(item)} />
      ))}
    </Screen>
  );
}

const clockOf = (minutes: number) =>
  `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;

export function ShopHours(props: {
  readonly place: Answer<PlaceState> | null;
  readonly onRetry: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { place } = props;
  const days = ["0", "1", "2", "3", "4", "5", "6"] as const;
  return (
    <Screen
      title={t("hours.title")}
      onBack={props.onBack}
      footer={
        <>
          <Button kind="second" icon="again" label={t("again")} onPress={props.onRetry} />
          <CallSupport kind="link" />
        </>
      }
    >
      {place?.state === "OK" ? (
        <>
          <Card>
            <Facts
              rows={days.map((day, index) => {
                const open = place.value.week[index];
                const hours = open
                  ? t("hours.fromTo", { from: clockOf(open.opens), to: clockOf(open.closes) })
                  : t("hours.closed");
                return [t(`week.${day}`), hours];
              })}
            />
          </Card>
          <Space space={place.value.space} />
          <AsOfTime atMs={place.asOfMs} />
        </>
      ) : (
        <Notice tone="neutral" icon="info" title={t("counter.stateMissing")} />
      )}
      <Words>{t("hours.change")}</Words>
    </Screen>
  );
}
