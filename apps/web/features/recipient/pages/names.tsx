import type { Money } from "../../../lib/format/values";
import { Ask, Box, Press } from "../parts";
import type { PageId, View } from "../view";

/** One press sends the code to the phone. Once it was typed, the page is read again. */
export const seeNames = (page: PageId) => ({
  acts: { seeNames: () => Promise.resolve({ go: page }) },
  phoneActs: { seeNames: "see" as const },
});

export function WhoSentIt({ view }: { view: View }) {
  const { t } = view.words;
  return (
    <Box title={t("names.title")}>
      <p>{t("names.body")}</p>
      <p>{t("names.none")}</p>
      <Ask view={view}>
        <Press action="seeNames" icon="eye">
          {t("names.show")}
        </Press>
      </Ask>
    </Box>
  );
}

export function WhereToPay({
  at,
  amount,
  view,
}: {
  at: "shop" | "door";
  amount: Money;
  view: View;
}) {
  const { t, money } = view.words;
  return (
    <Box title={t("names.pay", { amount: money(amount) })}>
      <p>{t(`names.pay.${at}`)}</p>
      <Ask view={view}>
        <Press action="seeNames" icon="eye">
          {t("names.pay.show")}
        </Press>
      </Ask>
    </Box>
  );
}
