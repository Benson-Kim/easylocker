import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { RefusedGoods, RefusedGoodsAnswer } from "./port";

const names: Record<RefusedGoods, MessageKey> = {
  CASH: "refusedGoods.CASH",
  MEDICINES: "refusedGoods.MEDICINES",
  ALCOHOL: "refusedGoods.ALCOHOL",
  TOBACCO: "refusedGoods.TOBACCO",
  PERISHABLES: "refusedGoods.PERISHABLES",
  WEAPONS: "refusedGoods.WEAPONS",
  ILLEGAL_DRUGS: "refusedGoods.ILLEGAL_DRUGS",
  EXPLOSIVES: "refusedGoods.EXPLOSIVES",
  POISONS: "refusedGoods.POISONS",
  LIVE_ANIMALS: "refusedGoods.LIVE_ANIMALS",
  WILDLIFE_GOODS: "refusedGoods.WILDLIFE_GOODS",
  COUNTERFEITS: "refusedGoods.COUNTERFEITS",
  JEWELLERY: "refusedGoods.JEWELLERY",
  IDENTITY_AND_CARDS: "refusedGoods.IDENTITY_AND_CARDS",
  LOOSE_BATTERIES: "refusedGoods.LOOSE_BATTERIES",
  BARE_BLADES: "refusedGoods.BARE_BLADES",
};

/** A newer server can name goods this page has no words for. They are shown as sent. */
export function nameOfGoods(category: string, t: Translator["t"]): string {
  return Object.hasOwn(names, category) ? t(names[category as RefusedGoods]) : category;
}

export function namesOfGoods(categories: readonly string[], t: Translator["t"]): string {
  return categories.map((category) => nameOfGoods(category, t)).join(", ");
}

/** Taking the last one off is not the same as saying that there are none, so it asks again. */
export function toggled(
  answer: RefusedGoodsAnswer | null,
  listVersion: number,
  category: RefusedGoods,
): RefusedGoodsAnswer | null {
  const before = answer?.contains ?? [];
  const contains = before.includes(category)
    ? before.filter((one) => one !== category)
    : [...before, category];
  return contains.length > 0 ? { listVersion, contains } : null;
}
