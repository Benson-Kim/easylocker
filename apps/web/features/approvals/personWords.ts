import type { Words } from "../../components/staff/words";

/** Who it was, as well as this page knows it. */
export function whoWords(
  { id, name }: { id: string | null; name: string | null },
  isMe: (id: string) => boolean,
  { t }: Pick<Words, "t">,
): string {
  if (id === null) return t("approval.byServer");
  return isMe(id) ? t("staff.you") : (name ?? t("staff.colleague"));
}
