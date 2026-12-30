/** What a seller can pick from. The server will decide these later, so nothing else repeats them. */
export const SIZE_PRESETS = [
  { id: "small", lengthCm: 55, widthCm: 35, heightCm: 6 },
  { id: "medium", lengthCm: 55, widthCm: 35, heightCm: 16 },
  { id: "large", lengthCm: 55, widthCm: 35, heightCm: 35 },
] as const;
export type SizePresetId = (typeof SIZE_PRESETS)[number]["id"];

/** The top of each band is what is sent, so a parcel is never declared lighter than it is. */
export const WEIGHT_BANDS_KG = [2, 5, 10, 15] as const;

export const HEAVIEST_PARCEL_KG = 15;
