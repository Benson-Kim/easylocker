import type { DetailItem } from "../../components/DetailList";
import { formatPhone } from "../../lib/format/phone";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { OrganisationDetails } from "./port";

type Words = Pick<Translator, "t">;

const standings: Readonly<Record<string, MessageKey>> = {
  active: "organisation.standing.active",
  pending: "organisation.standing.pending",
  suspended: "organisation.standing.suspended",
};

export interface OrganisationScreen {
  standing: string;
  legal: DetailItem[];
  contact: DetailItem[];
}

export function organisationScreen(details: OrganisationDetails, { t }: Words): OrganisationScreen {
  const { status, name, legalType, taxNumber, phone, email, address } = details;
  const standing = Object.hasOwn(standings, status) ? standings[status] : undefined;
  return {
    standing: t(standing ?? "organisation.standing.closed"),
    legal: [
      { label: t(`organisation.name.${legalType}`), value: name },
      ...(taxNumber ? [{ label: t("organisation.taxNumber"), value: taxNumber }] : []),
      { label: t("organisation.type"), value: t(`organisation.type.${legalType}`) },
    ],
    contact: [
      { label: t("signIn.phone"), value: formatPhone(phone) },
      ...(email ? [{ label: t("organisation.email"), value: email }] : []),
      ...(address ? [{ label: t("recipients.address"), value: address }] : []),
    ],
  };
}
