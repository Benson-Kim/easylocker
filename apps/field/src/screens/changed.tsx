import { useText } from "../i18n/translate";
import { Button, Notice, Words } from "../ui/basics";
import { CallSupport, useWhen } from "../ui/parts";
import type { Change } from "../work/parcelBook";
import { ending } from "./handover";

/** The server has a parcel somewhere else than this phone thought. It stays until it is read. */
export function Changed(props: {
  readonly change: Change;
  readonly number: string | null;
  readonly onRead: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const { isWithMe, isByPerson, correctedAtMs } = props.change;
  const side = isWithMe ? "back" : "gone";
  const how = () => {
    if (correctedAtMs !== null) return t(`change.${side}.person`, { time: when(correctedAtMs) });
    return t(isByPerson ? `change.${side}.decided` : `change.${side}.phone`);
  };
  return (
    <Notice
      tone="attention"
      icon="attention"
      title={t(`change.${side}`, { ending: ending(props.number) })}
    >
      <>
        <Words>{how()}</Words>
        <Words>{t(isWithMe ? "change.back.notHere" : "change.gone.here")}</Words>
        <CallSupport />
        <Button kind="second" label={t("change.read")} onPress={props.onRead} />
      </>
    </Notice>
  );
}
