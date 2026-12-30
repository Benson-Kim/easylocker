import { formatReference } from "../../lib/format/reference";
import type { Translator } from "../../lib/i18n/translate";
import type { DocumentTrouble } from "./useDocuments";

export function troubleWords(trouble: DocumentTrouble, { t }: Pick<Translator, "t">): string {
  if (trouble.kind === "unknown") return t("register.document.unknown");
  const reference = trouble.reference
    ? t("sync.refused.reference", { reference: formatReference(trouble.reference) })
    : "";
  return `${t("register.document.refused")} ${reference}`.trim();
}
