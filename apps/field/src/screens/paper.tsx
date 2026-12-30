import { useText } from "../i18n/translate";
import { Button, Card, Facts, Notice, Points, Words } from "../ui/basics";
import { Say, sayIn, Screen } from "../ui/field";
import { AsOfTime, CallSupport } from "../ui/parts";
import { Shell } from "../ui/shell";
import { ending } from "./handover";
import type { Side } from "./handOff";

/** To be read before it happens, and written on the wall: a dead phone shows no page. */
export function DeadPhone(props: {
  readonly side: Side;
  readonly onCopy: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { side } = props;
  return (
    <Screen
      title={t("dead.title")}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="write" label={t("dead.copy")} onPress={props.onCopy} />
          <CallSupport />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {t(`dead.${side}`)}
      </Words>
      <Card>
        <Points
          isNumbered
          items={[
            t(`dead.${side}.1`),
            t(`dead.${side}.2`),
            t(`dead.${side}.3`),
            t(`dead.${side}.4`),
          ]}
        />
      </Card>
      <Say to="customer" words={sayIn("dead.say")} />
      <Notice tone="neutral" icon="info" title={t("dead.notYet")}>
        {t("dead.notYet.line")}
      </Notice>
    </Screen>
  );
}

/** Large, sorted, and nothing on it that a stranger could use. */
export function ListToCopy(props: {
  readonly groups: readonly { readonly name: string; readonly numbers: readonly string[] }[];
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { now } = Shell.use();
  const { groups } = props;
  return (
    <Screen
      title={t("copy.title")}
      onBack={props.onBack}
      footer={<Button label={t("done")} onPress={props.onBack} />}
    >
      <Words>{t(groups.length === 0 ? "copy.none" : "copy.line")}</Words>
      <AsOfTime atMs={now()} />
      {groups.map(({ name, numbers }) => (
        <Card key={name} title={name}>
          <Facts
            rows={numbers.map((number, index) => [String(index + 1), ending(number)] as const)}
          />
        </Card>
      ))}
      <Notice tone="attention" icon="lock" title={t("copy.never")} />
    </Screen>
  );
}
