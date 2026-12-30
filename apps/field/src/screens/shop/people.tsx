import { useState } from "react";

import { useText } from "../../i18n/translate";
import type { Place } from "../../server/places";
import type { Person } from "../../server/session";
import { type Duty, toldApart } from "../../shop/people";
import { Button, Card, Notice, Row, Words } from "../../ui/basics";
import { Screen } from "../../ui/field";
import { CallSupport, Fetched, useWhen } from "../../ui/parts";
import type { Answer } from "../../work/answer";

const where = ({ area, address }: Place) => [area, address].filter(Boolean).join(", ");

export function PickPlace(props: {
  readonly places: Answer<readonly Place[]> | null;
  readonly onChosen: (place: Place) => unknown;
  readonly onRetry: () => unknown;
  readonly onOther: () => unknown;
}) {
  const { t } = useText();
  const [chosen, setChosen] = useState<Place | null>(null);
  const { places } = props;
  const only = places?.state === "OK" && places.value.length === 1 ? places.value[0] : null;
  const place = chosen ?? only ?? null;
  const step = t("start.step", { n: 2 });
  if (place !== null) {
    return (
      <Screen
        title={t("app.name")}
        step={step}
        hasSync={false}
        footer={
          <>
            <Button icon="shop" label={t("place.yes")} onPress={() => props.onChosen(place)} />
            <Button
              kind="second"
              label={t("place.no")}
              onPress={only ? props.onOther : () => setChosen(null)}
            />
          </>
        }
      >
        <Words>{t("place.will")}</Words>
        <Card>
          <Words kind="heading" isHeading>
            {place.name}
          </Words>
          <Words>{where(place)}</Words>
        </Card>
        <Words>{t("pair.shop.belongs")}</Words>
        <Words kind="strong">{t("place.right")}</Words>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("app.name")}
      step={step}
      hasSync={false}
      footer={
        <>
          <CallSupport />
          <Button kind="link" label={t("place.otherNumber")} onPress={props.onOther} />
        </>
      }
    >
      <Fetched answer={places} missing={t("place.missing")} onRetry={props.onRetry}>
        {(found) =>
          found.length === 0 ? (
            <Notice tone="attention" icon="shop" title={t("place.none")}>
              {t("place.none.line")}
            </Notice>
          ) : (
            <>
              <Words kind="heading" isHeading>
                {t("place.pick")}
              </Words>
              {found.map((one) => (
                <Row
                  key={one.id}
                  icon="shop"
                  title={one.name}
                  line={where(one)}
                  onPress={() => setChosen(one)}
                />
              ))}
            </>
          )
        }
      </Fetched>
      {places?.state === "NO_NETWORK" && (
        <Button kind="second" icon="again" label={t("again")} onPress={props.onRetry} />
      )}
    </Screen>
  );
}

/** Why the page came up. Nobody asked for it, except with `CHOSEN`. */
export type WhyAsk = "START" | "QUIET" | "NEW_DAY" | "NEEDED" | "CHOSEN";

const whys = {
  START: null,
  CHOSEN: null,
  QUIET: "duty.quiet",
  NEW_DAY: "duty.newDay",
  NEEDED: "duty.needed",
} as const;

/**
 * The person taps a name. The one from before is marked and never chosen already: a button that
 * only says "still me" is pressed without reading.
 */
export function WhoIsHere(props: {
  readonly why: WhyAsk;
  readonly people: readonly Person[];
  readonly duty: Duty | null;
  readonly isOnline: boolean;
  readonly refused: "NOT_HERE" | "NO_NETWORK" | null;
  readonly onPick: (person: Person) => unknown;
  readonly onNew: () => void;
  /** Null when the step that brought them here makes a record. */
  readonly onWatch: (() => unknown) | null;
  readonly onBack: (() => void) | null;
}) {
  const { t } = useText();
  const when = useWhen();
  const { people, duty, why } = props;
  const reason = whys[why];
  return (
    <Screen title={t("duty.title")} onBack={props.onBack}>
      <Words kind="heading" isHeading>
        {t("duty.who")}
      </Words>
      {reason !== null && <Words>{t(reason)}</Words>}
      {props.refused === "NOT_HERE" && (
        <Notice tone="failed" icon="wrong" title={t("duty.notHere")} isAnnounced>
          {t("place.none.line")}
        </Notice>
      )}
      {props.refused === "NO_NETWORK" && (
        <Notice tone="attention" icon="offline" title={t("duty.cannotTell")} isAnnounced>
          {t("duty.cannotTell.line")}
        </Notice>
      )}
      {people.length > 0 && <Words kind="strong">{t("duty.tap")}</Words>}
      {people.map((person) => {
        const isLast = duty?.kind === "SERVING" && duty.person.id === person.id;
        const line = [
          toldApart(people, person) ? t("duty.ending", { ending: person.ending }) : null,
          isLast ? t("duty.since", { time: when(duty.sinceMs) }) : t("duty.before"),
        ];
        return (
          <Row
            key={person.id}
            icon="person"
            isStrong={isLast}
            title={person.name}
            line={line.filter(Boolean).join(". ")}
            onPress={() => props.onPick(person)}
          />
        );
      })}
      {props.isOnline ? (
        <Row icon="person" title={t("duty.someoneNew")} onPress={props.onNew} />
      ) : (
        <Notice tone="neutral" icon="offline" title={t("duty.offline")}>
          {t("duty.offline.line")}
        </Notice>
      )}
      {props.onWatch && (
        <Button kind="second" icon="eye" label={t("duty.watch")} onPress={props.onWatch} />
      )}
      <Notice tone="neutral" icon="info" title={t("duty.name")}>
        {t("duty.name.line")}
      </Notice>
    </Screen>
  );
}

/** Someone who no longer works here. Nothing that they recorded goes away. */
export function LeavePhone(props: {
  readonly name: string | null;
  readonly onLeave: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { name } = props;
  return (
    <Screen
      title={t("leave.title")}
      onBack={props.onBack}
      footer={
        name === null ? (
          <Button label={t("ok")} onPress={props.onBack} />
        ) : (
          <>
            <Button kind="danger" icon="signOut" label={t("leave.do")} onPress={props.onLeave} />
            <Button kind="second" label={t("leave.stay")} onPress={props.onBack} />
          </>
        )
      }
    >
      <Words kind="heading" isHeading>
        {name === null ? t("duty.watching") : t("leave.who", { name })}
      </Words>
      <Words>{t("leave.line")}</Words>
    </Screen>
  );
}
