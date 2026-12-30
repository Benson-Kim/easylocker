import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { OffWhy } from "./OffWhy";

/** The server knows a colleague's own parcels only by the numbers and sellers it has on record. */
export function OwnParcelNote() {
  const { t } = useLanguage();
  return <OffWhy>{t("staff.ownParcel")}</OffWhy>;
}
