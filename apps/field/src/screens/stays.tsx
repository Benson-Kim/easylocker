import { useText } from "../i18n/translate";
import { Notice, Row, Words } from "../ui/basics";
import { Result, Say, sayIn, Screen } from "../ui/field";
import { CallSupport } from "../ui/parts";
import { ending } from "./handover";

/** In front of everything that would let the parcel go. Why it was stopped is never said here. */
export function StaysWithYou(props: {
  readonly number: string | null;
  readonly onPolice: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  return (
    <Screen
      title={t("stays.title")}
      onBack={props.onBack}
      footer={
        <>
          <CallSupport kind="main" />
          <Row icon="forbidden" title={t("help.WANTS_PARCEL")} onPress={props.onPolice} />
        </>
      }
    >
      <Result
        tone="attention"
        icon="stop"
        title={t("stays.title")}
        line={t("stays.line", { ending: ending(props.number) })}
      />
      <Words>{t("stays.closed")}</Words>
      <Say to="customer" words={sayIn("stays.say")} />
      <Words>{t("stays.until")}</Words>
    </Screen>
  );
}

export function NotOnThisList(props: { readonly numbers: readonly (string | null)[] }) {
  const { t } = useText();
  if (props.numbers.length === 0) return null;
  return (
    <Notice
      tone="attention"
      icon="stop"
      title={t("stays.left", { ending: props.numbers.map(ending).join(", ") })}
    />
  );
}

export function MustStay(props: { readonly number: string | null; readonly onOpen: () => void }) {
  const { t } = useText();
  return (
    <Row
      isStrong
      icon="stop"
      title={t("stays.title")}
      line={t("stays.number", { ending: ending(props.number) })}
      onPress={props.onOpen}
    />
  );
}
