import { useText } from "../../i18n/translate";
import { Button, Card, Notice, Row, Words } from "../../ui/basics";
import { Screen } from "../../ui/field";
import { Fetched, useWhen } from "../../ui/parts";
import type { Answer } from "../../work/answer";
import type { Leaving } from "../../work/shopPorts";

export function RidersToday(props: {
  readonly leaving: Answer<readonly Leaving[]> | null;
  readonly onArrives: () => void;
  readonly onTakes: (parcelIds: readonly string[]) => void;
  readonly onRetry: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const who = ({ rider, carrier }: Leaving) =>
    rider !== null ? rider.name : t("riders.any", { name: carrier ?? "" });
  return (
    <Screen
      title={t("riders.title")}
      tab="riders"
      footer={
        <>
          <Button icon="box" label={t("riders.arrives")} onPress={props.onArrives} />
          <Button
            kind="second"
            icon="vehicle"
            label={t("riders.takes")}
            onPress={() => props.onTakes([])}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t("riders.leaves")}
      </Words>
      <Fetched answer={props.leaving} missing={t("riders.leaves.missing")} onRetry={props.onRetry}>
        {(leaving) =>
          leaving.length === 0 ? (
            <Notice tone="neutral" icon="info" title={t("riders.nothing")} />
          ) : (
            <Card>
              {leaving.map((one) => (
                <Row
                  key={one.id}
                  icon="vehicle"
                  title={who(one)}
                  line={
                    one.atMs === null
                      ? t("riders.parcels", { n: one.parcelIds.length })
                      : t("riders.comes", { n: one.parcelIds.length, time: when(one.atMs) })
                  }
                  onPress={() => props.onTakes(one.parcelIds)}
                />
              ))}
            </Card>
          )
        }
      </Fetched>
    </Screen>
  );
}
