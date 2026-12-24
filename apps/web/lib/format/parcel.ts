import type { ParcelSize } from "@easylocker/rules";

import type { MessageKey } from "../i18n/translate";

const MM_PER_CM = 10;
const G_PER_KG = 1000;

export function formatSides({ lengthMm, widthMm, heightMm }: Omit<ParcelSize, "weightG">): string {
  return `${[lengthMm, widthMm, heightMm].map((side) => side / MM_PER_CM).join(" × ")} cm`;
}

export function formatWeight(weightG: number): string {
  return `${weightG / G_PER_KG} kg`;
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
