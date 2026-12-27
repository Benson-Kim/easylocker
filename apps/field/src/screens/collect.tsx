import { fitProblems, type ParcelSize } from "@easylocker/rules";
import { useState } from "react";
import { View } from "react-native";

import { useText } from "../i18n/translate";
import {
  Button,
  Card,
  Choice,
  Facts,
  Notice,
  Pair,
  PictureChoice,
  Points,
  Words,
} from "../ui/basics";
import { Field, Result, Say, sayIn, Screen } from "../ui/field";
import { CallSupport, inGroups, Quote } from "../ui/parts";
import { space } from "../theme/tokens";
import { ThingPicture } from "../ui/things";
import type { JobParcel } from "../work/ports";
import { inBagsOfFlour, mustMeasure, type Thing, THINGS } from "../work/sizes";

export function ToCollect(props: {
  readonly parcels: readonly JobParcel[];
  readonly done: ReadonlySet<string>;
}) {
  const { t } = useText();
  return (
    <Card title={t("collect.here", { n: props.parcels.length })}>
      {props.parcels.map(({ parcelId, trackingNumber, contents }) => {
        const isDone = props.done.has(parcelId);
        return (
          <Points
            key={parcelId}
            icon={isDone ? "right" : "dash"}
            items={[
              [inGroups(trackingNumber), contents, isDone ? t("collect.have") : null]
                .filter((part) => part !== null)
                .join(". "),
            ]}
          />
        );
      })}
    </Card>
  );
}

const WHOLE = /^\d{1,3}$/;
const KILOS = /^\d{1,3}([.,]\d)?$/;

/** What the rider measured. Weight is null when there is no scale: nobody may guess it. */
export interface Measured {
  readonly sidesMm: readonly [number, number, number];
  readonly weightG: number | null;
}

/** Tapes and scales are not exact: 1 cm and half a kilo over still fit. */
const LEEWAY = { mm: 10, g: 500 };

export function measuredProblems(measured: Measured, booked: ParcelSize) {
  const [lengthMm, widthMm, heightMm] = measured.sidesMm;
  const weightG = measured.weightG ?? 1;
  const limit = {
    lengthMm: booked.lengthMm + LEEWAY.mm,
    widthMm: booked.widthMm + LEEWAY.mm,
    heightMm: booked.heightMm + LEEWAY.mm,
    weightG: booked.weightG + LEEWAY.g,
  };
  return fitProblems({ lengthMm, widthMm, heightMm, weightG }, limit);
}

export function Measure(props: {
  readonly number: string;
  readonly booked: { readonly name: string; readonly size: ParcelSize };
  readonly start?: readonly [string, string, string, string];
  readonly onMeasured: (measured: Measured) => void;
  readonly onDamaged: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [start] = useState(props.start ?? (["", "", "", ""] as const));
  const [long, setLong] = useState<string>(start[0]);
  const [wide, setWide] = useState<string>(start[1]);
  const [high, setHigh] = useState<string>(start[2]);
  const [weight, setWeight] = useState<string>(start[3]);
  const [hasScale, setHasScale] = useState(true);
  const sides = [long, wide, high];
  const hasSides = sides.every((side) => WHOLE.test(side) && Number(side) > 0);
  const kilos = Number(weight.replace(",", "."));
  const hasWeight = !hasScale || (KILOS.test(weight) && kilos > 0);
  const send = () => {
    const [a = 0, b = 0, c = 0] = sides.map((side) => Number(side) * 10);
    props.onMeasured({ sidesMm: [a, b, c], weightG: hasScale ? Math.round(kilos * 1_000) : null });
  };
  return (
    <Screen
      title={t("collect.title")}
      step={t("door.step", { n: 2, of: 4 })}
      onBack={props.onBack}
      footer={
        <>
          <Button label={t("measure.check")} isDisabled={!hasSides || !hasWeight} onPress={send} />
          <Button
            kind="second"
            icon="danger"
            label={t("measure.wrong")}
            onPress={props.onDamaged}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("measure.title")}
      </Words>
      <Words>
        {t("measure.booked", {
          number: inGroups(props.number),
          size: props.booked.name,
          kg: props.booked.size.weightG / 1_000,
        })}
      </Words>
      <Words>{t("measure.leeway")}</Words>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: space.xs }}>
        {(
          [
            ["measure.long", long, setLong],
            ["measure.wide", wide, setWide],
            ["measure.high", high, setHigh],
          ] as const
        ).map(([label, value, set]) => (
          <View key={label} style={{ flexGrow: 1, flexBasis: 90 }}>
            <Field label={t(label)} value={value} onChange={set} keyboard="decimal-pad" />
          </View>
        ))}
      </View>
      {hasScale ? (
        <Field label={t("measure.kg")} value={weight} onChange={setWeight} keyboard="decimal-pad" />
      ) : (
        <Notice tone="neutral" icon="info" title={t("measure.noScale")}>
          {t("measure.noScale.line")}
        </Notice>
      )}
      <Button
        kind="link"
        label={t(hasScale ? "measure.haveNone" : "measure.haveOne")}
        onPress={() => setHasScale(!hasScale)}
      />
    </Screen>
  );
}

const cm = (sidesMm: readonly number[]) => sidesMm.map((side) => side / 10).join(" × ");

export function MeasureResult(props: {
  readonly measured: Measured;
  readonly booked: { readonly name: string; readonly size: ParcelSize };
  readonly onNext: () => void;
  readonly onMeasureAgain: () => void;
  readonly onDamaged: () => void;
  readonly onLeave: () => void;
}) {
  const { t } = useText();
  const { measured, booked } = props;
  const problems = measuredProblems(measured, booked.size);
  const fits = problems.length === 0;
  const { lengthMm, widthMm, heightMm, weightG } = booked.size;
  const mark = (isOver: boolean) => t(isOver ? "measure.over" : "measure.fits");
  const weight = measured.weightG === null ? null : String(measured.weightG / 1_000);
  return (
    <Screen
      title={t("collect.title")}
      step={t("door.step", { n: 2, of: 4 })}
      onBack={props.onMeasureAgain}
      footer={
        fits ? (
          <>
            <Button label={t("look.allRight")} onPress={props.onNext} />
            <Button
              kind="second"
              icon="danger"
              label={t("measure.wrong")}
              onPress={props.onDamaged}
            />
          </>
        ) : (
          <>
            <Button label={t("measure.again")} onPress={props.onMeasureAgain} />
            <Button kind="second" label={t("keep.leaveWithSeller")} onPress={props.onLeave} />
            <CallSupport kind="link" />
          </>
        )
      }
    >
      <Result
        tone={fits ? "done" : "attention"}
        icon={fits ? "right" : "pause"}
        title={t(fits ? "measure.ok" : "measure.stop")}
        line={t(fits ? "measure.ok.line" : "measure.stop.line")}
      />
      <Card>
        <Facts
          rows={[
            [t("measure.size"), t("measure.cm", { sides: cm([lengthMm, widthMm, heightMm]) })],
            [
              t("measure.found"),
              `${t("measure.cm", { sides: cm(measured.sidesMm) })}. ${mark(problems.includes("TOO_LARGE"))}`,
            ],
            [t("measure.upTo"), t("measure.weight", { kg: weightG / 1_000 })],
            [
              t("measure.found"),
              weight === null
                ? t("measure.notWeighed")
                : `${t("measure.weight", { kg: weight })}. ${mark(problems.includes("TOO_HEAVY"))}`,
            ],
          ]}
        />
      </Card>
      {fits ? (
        <Card title={t("look.is")}>
          <Points icon="dash" items={[t("outside.closed"), t("outside.label")]} />
        </Card>
      ) : (
        <Say to="seller" words={sayIn("measure.say", { name: booked.name, kg: weightG / 1_000 })} />
      )}
    </Screen>
  );
}

/** Before the code: one look at the size and the outside. A tape is needed only when in doubt. */
export function LookItOver(props: {
  readonly number: string | null;
  /** Null when this phone was never told what was booked. */
  readonly booked: { readonly name: string; readonly size: ParcelSize } | null;
  readonly start?: Thing;
  readonly onNext: () => void;
  readonly onMeasure: (() => void) | null;
  readonly onDamaged: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { booked, onMeasure } = props;
  const [seen, setSeen] = useState<Thing | null>(props.start ?? null);
  const isDoubtful = seen !== null && booked !== null && mustMeasure(seen, booked.size);
  const kg = booked === null ? 0 : booked.size.weightG / 1_000;
  const checks = [t("outside.closed"), t("outside.label")];
  if (booked !== null) {
    checks.push(t("look.weight", { kg, n: inBagsOfFlour(booked.size.weightG) }));
  }
  return (
    <Screen
      title={t("collect.title")}
      step={t("door.step", { n: 2, of: 4 })}
      onBack={props.onBack}
      footer={
        <>
          {isDoubtful && onMeasure !== null ? (
            <Button label={t("look.measure")} onPress={onMeasure} />
          ) : (
            <Button
              label={t("look.allRight")}
              isDisabled={booked !== null && seen === null}
              onPress={props.onNext}
            />
          )}
          <Pair>
            {!isDoubtful && onMeasure !== null && (
              <Button kind="second" label={t("look.notSure")} onPress={onMeasure} />
            )}
            <Button kind="second" label={t("measure.wrong")} onPress={props.onDamaged} />
          </Pair>
        </>
      }
    >
      {booked === null ? (
        <Notice tone="neutral" icon="info" title={t("measure.unknown")}>
          {t("measure.unknown.line")}
        </Notice>
      ) : (
        <>
          <Words kind="heading" isHeading>
            {t("look.size")}
          </Words>
          <PictureChoice
            value={seen}
            onChange={setSeen}
            options={THINGS.map(({ name }) => ({
              value: name,
              label: t(`thing.${name}`),
              picture: <ThingPicture thing={name} />,
            }))}
          />
        </>
      )}
      {isDoubtful ? (
        <Notice tone="attention" icon="attention" title={t("look.bigger")} isAnnounced>
          {t("look.bigger.line", { size: booked.name })}
        </Notice>
      ) : (
        <Card title={t("look.is")}>
          <Points icon="dash" items={checks} />
        </Card>
      )}
    </Screen>
  );
}

export function DamagedBefore(props: {
  readonly onPacked: () => void;
  readonly onLeave: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("collect.title")}
      footer={
        <>
          <Button label={t("damaged.packed")} onPress={props.onPacked} />
          <Button kind="second" label={t("keep.leaveWithSeller")} onPress={props.onLeave} />
        </>
      }
    >
      <Result tone="attention" icon="pause" title={t("damaged.title")} line={t("damaged.line")} />
      <Say to="seller" words={sayIn("damaged.say")} />
    </Screen>
  );
}

export function Collected(props: {
  readonly parcel: {
    readonly number: string | null;
    readonly goesTo: string | null;
    readonly by: string | null;
  };
  readonly at: string;
  readonly isSent: boolean;
  readonly isReturn?: boolean;
  readonly onNext: () => void;
  readonly onDone: () => void;
}) {
  const { t } = useText();
  const { parcel, isSent } = props;
  if (props.isReturn) {
    return (
      <Screen
        title={t("return.title")}
        footer={<Button label={t("done")} onPress={props.onDone} />}
      >
        <Result
          tone={isSent ? "done" : "attention"}
          icon={isSent ? "right" : "upload"}
          title={t("return.done")}
          line={props.at}
          isSaved={isSent ? "SENT" : "WAITING"}
        />
        <Words>{t(isSent ? "given.done" : "given.proof")}</Words>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("collect.title")}
      step={t("door.step", { n: 4, of: 4 })}
      footer={
        <>
          <Button icon="scan" label={t("collect.scanNext")} onPress={props.onNext} />
          <Button kind="second" label={t("collect.doneHere")} onPress={props.onDone} />
        </>
      }
    >
      <Result
        tone={isSent ? "done" : "attention"}
        icon={isSent ? "right" : "upload"}
        title={t("collect.youHaveIt")}
        line={props.at}
        isSaved={isSent ? "SENT" : "WAITING"}
      />
      <Card>
        <Facts
          rows={[
            [
              t("parcel.number"),
              parcel.number === null ? t("parcel.unknownNumber") : inGroups(parcel.number),
            ],
            [t("collect.goesTo"), parcel.goesTo ?? t("collect.goesTo.unknown")],
            parcel.by === null ? null : [t("bringBy"), parcel.by],
          ]}
        />
      </Card>
      <Words>{t("collect.yours")}</Words>
    </Screen>
  );
}

export function MayNotTake(props: {
  readonly why: "OTHER_RIDER" | "FEE" | "FIRST_PARCEL";
  readonly number: string;
  readonly onAgain: () => unknown;
  readonly onLeave: () => void;
}) {
  const { t } = useText();
  const { why } = props;
  return (
    <Screen
      title={t("collect.title")}
      footer={
        <>
          <Button
            icon={why === "FEE" ? "again" : "scan"}
            label={t(why === "FEE" ? "again" : "scan.again")}
            onPress={props.onAgain}
          />
          <Button kind="second" label={t("keep.leaveWithSeller")} onPress={props.onLeave} />
        </>
      }
    >
      <Result
        tone="attention"
        icon={why === "FEE" ? "wallet" : why === "FIRST_PARCEL" ? "eye" : "forbidden"}
        title={t(`mayNot.${why}`)}
        line={inGroups(props.number)}
      />
      <Words>{t(`mayNot.${why}.line`)}</Words>
      {why !== "OTHER_RIDER" && <Say to="seller" words={sayIn(`mayNot.${why}.say`)} />}
    </Screen>
  );
}

export function SellerNoCode(props: {
  readonly onHasIt: () => void;
  readonly onLeave: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("collect.title")}
      onBack={props.onHasIt}
      footer={
        <>
          <Button label={t("keep.typeNew")} onPress={props.onHasIt} />
          <Button kind="second" label={t("keep.leaveWithSeller")} onPress={props.onLeave} />
          <CallSupport kind="link" />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("pad.sellerNoCode")}
      </Words>
      <Say to="seller" words={sayIn("sellerNoCode.say")} />
      <Words>{t("sellerNoCode.line")}</Words>
    </Screen>
  );
}

const notReady = ["packed", "closed", "nobody", "later", "other"] as const;
export type NotReady = (typeof notReady)[number];

export function NotCollected(props: {
  readonly state: "ASK" | "NOT_AVAILABLE";
  readonly arrived: string | null;
  readonly onSave: (why: NotReady) => unknown;
  readonly onDone: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [why, setWhy] = useState<NotReady | null>(null);
  if (props.state === "NOT_AVAILABLE") {
    return (
      <Screen
        title={t("notCollected.title")}
        onBack={props.onBack}
        footer={
          <>
            <CallSupport kind="main" />
            <Button kind="second" label={t("done")} onPress={props.onDone} />
          </>
        }
      >
        <Notice tone="attention" icon="info" title={t("notCollected.cannot")} isAnnounced>
          {t("notCollected.cannot.line")}
        </Notice>
        <Words>{t("notCollected.stays")}</Words>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("notCollected.title")}
      onBack={props.onBack}
      footer={
        <Button
          label={t("notCollected.save")}
          isDisabled={why === null}
          onPress={() => why && props.onSave(why)}
        />
      }
    >
      <Words kind="heading" isHeading>
        {t("not.what")}
      </Words>
      <Choice
        value={why}
        onChange={setWhy}
        options={notReady.map((value) => ({ value, label: t(`notCollected.${value}`) }))}
      />
      {props.arrived !== null && <Words>{t("arrivedAt", { time: props.arrived })}</Words>}
      <Words>{t("notCollected.stays")}</Words>
    </Screen>
  );
}

/** The seller cancelled after the parcel was taken, before this phone could hear of it. */
export function BringBack(props: {
  readonly number: string;
  readonly cancelledAt: string;
  readonly takenAt: string;
  readonly takeTo: string;
  readonly reference: string | null;
  readonly onReturn: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("parcel.number")}
      footer={<Button label={t("known.return")} onPress={props.onReturn} />}
    >
      <Result
        tone="attention"
        icon="turnBack"
        title={t("bringBack.title")}
        line={inGroups(props.number)}
      />
      <Words>{t("bringBack.line", { cancelled: props.cancelledAt, taken: props.takenAt })}</Words>
      <Card>
        <Facts rows={[[t("takeItTo"), props.takeTo]]} />
      </Card>
      <Quote reference={props.reference} />
    </Screen>
  );
}
