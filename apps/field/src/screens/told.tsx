import type { PlainKey } from "../i18n/translate";
import { useText } from "../i18n/translate";
import type { Tone } from "../theme/tokens";
import { Notice, Words } from "../ui/basics";
import type { IconName } from "../ui/icons";

/** Who knows about it. Only an answer from the server makes it more than nobody. */
export type ToldState = "TELLING" | "TOLD" | "NOBODY" | "NO_NETWORK" | "UNKNOWN";

const looks: Readonly<
  Record<ToldState, { tone: Tone; icon: IconName; title: PlainKey; line: PlainKey | null }>
> = {
  TELLING: { tone: "neutral", icon: "sync", title: "told.telling", line: null },
  TOLD: { tone: "done", icon: "right", title: "told.yes", line: "told.yes.line" },
  NOBODY: {
    tone: "attention",
    icon: "attention",
    title: "told.nobody",
    line: "told.nobody.line",
  },
  NO_NETWORK: {
    tone: "attention",
    icon: "offline",
    title: "told.nobody",
    line: "told.nobody.offline",
  },
  UNKNOWN: { tone: "unknown", icon: "question", title: "told.unknown", line: "told.nobody.line" },
};

/** Someone in danger must never believe that help knows when it does not. */
export function WhoKnows(props: { readonly told: ToldState; readonly isRecordSent?: boolean }) {
  const { t } = useText();
  const { tone, icon, title, line } = looks[props.told];
  return (
    <Notice tone={tone} icon={icon} title={t(title)} isAnnounced>
      <>
        {line !== null && <Words>{t(line)}</Words>}
        {props.isRecordSent && props.told !== "TOLD" && <Words>{t("told.record")}</Words>}
      </>
    </Notice>
  );
}
