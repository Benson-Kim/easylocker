import type { ParcelSize } from "@easylocker/rules";

import type { MessageKey, Translator } from "../i18n/translate";
import { SIZE_PRESETS, WEIGHT_BANDS_KG } from "../parcelSizes";

type Words = Pick<Translator, "t">;

const MM_PER_CM = 10;
const G_PER_KG = 1000;

export function formatSides({ lengthMm, widthMm, heightMm }: Omit<ParcelSize, "weightG">): string {
  return `${[lengthMm, widthMm, heightMm].map((side) => side / MM_PER_CM).join(" × ")} cm`;
}

export function formatWeight(weightG: number): string {
  return `${weightG / G_PER_KG} kg`;
}

/** A size someone picked is the most it can be. Only a size of their own is said as it is. */
export function sizeWords(size: Omit<ParcelSize, "weightG">, { t }: Words): string {
  const sides = formatSides(size);
  const isPicked = SIZE_PRESETS.some(
    ({ lengthCm, widthCm, heightCm }) =>
      size.lengthMm === lengthCm * MM_PER_CM &&
      size.widthMm === widthCm * MM_PER_CM &&
      size.heightMm === heightCm * MM_PER_CM,
  );
  return isPicked ? t("book.preset.size", { sides }) : sides;
}

/** The top of a band stands for everything under it, so it is never said as the weight itself. */
export function weightWords(weightG: number, { t }: Words): string {
  const weight = formatWeight(weightG);
  const isBand = WEIGHT_BANDS_KG.some((top) => top * G_PER_KG === weightG);
  return isBand ? t("book.band.upTo", { weight }) : weight;
}

const priceLines: Readonly<Record<string, MessageKey>> = {
  collect: "price.line.collect",
  line_haul: "price.line.lineHaul",
  carriage: "price.line.lineHaul",
  door: "price.line.door",
  locker_handling: "price.line.locker",
  point_handling: "price.line.point",
  return: "price.line.return",
  platform_fee: "price.line.platform",
  platform: "price.line.platform",
};

export function priceLineLabel(kind: string): MessageKey {
  return (Object.hasOwn(priceLines, kind) && priceLines[kind]) || "price.line.unknown";
}
