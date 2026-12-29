import { Platform } from "react-native";

/** The shared brand colours are the web's; `tokens.test.ts` compares them. */
export const color = {
  ink: "#17203A",
  inkPressed: "#0B1124",
  brand: "#FFC629",
  brandSoft: "#FFF3CC",
  link: "#08417B",
  text: "#17203A",
  textSecondary: "#475069",
  textDisabled: "#3D465C",
  onDark: "#FFFFFF",
  page: "#F3F5F8",
  surface: "#FFFFFF",
  surfaceSunk: "#E9ECF2",
  controlBorder: "#737D93",
  divider: "#D5DAE3",
  camera: "#0B1124",
} as const;

export interface ToneColours {
  readonly text: string;
  readonly fill: string;
  readonly edge: string;
  readonly mark: string;
  readonly isDashed: boolean;
}

/** Darker text than the web where a rider reads it in the sun: at least 7 to 1 on its own fill. */
export const tone = {
  neutral: { text: "#333B4F", fill: "#EEF0F4", edge: "#737D93", mark: "#3D465C", isDashed: false },
  sent: { text: "#0A4480", fill: "#E4EFFB", edge: "#3D7CBF", mark: "#0B4A8C", isDashed: false },
  done: { text: "#09522F", fill: "#E1F4E9", edge: "#2E8B5C", mark: "#0A5C35", isDashed: false },
  attention: {
    text: "#6B3900",
    fill: "#FFF0D6",
    edge: "#B86E00",
    mark: "#7A4100",
    isDashed: false,
  },
  failed: { text: "#8F0F1C", fill: "#FDE9E9", edge: "#C9353B", mark: "#A3131A", isDashed: false },
  unknown: { text: "#5B2A86", fill: "#FFFFFF", edge: "#7B45AB", mark: "#5B2A86", isDashed: true },
} as const satisfies Record<string, ToneColours>;

export type Tone = keyof typeof tone;

export const space = { xxs: 4, xs: 8, sm: 12, md: 16, lg: 20, xl: 24, xxl: 32 } as const;
export const radius = { tag: 6, control: 8, card: 12 } as const;

/** Larger than the web's, for one thumb, gloves and rain. */
export const size = {
  touch: 48,
  button: 52,
  buttonLarge: 60,
  key: 64,
  topBar: 60,
  icon: 20,
  iconLarge: 24,
  iconResult: 48,
} as const;

const family = (weight: "Regular" | "Bold") =>
  Platform.select({
    web: `'AtkinsonHyperlegible-${weight}', system-ui, sans-serif`,
    default: `AtkinsonHyperlegible-${weight}`,
  });

export const font = { regular: family("Regular"), bold: family("Bold") } as const;

export const text = {
  fact: { size: 40, line: 48, isBold: true },
  number: { size: 32, line: 40, isBold: true },
  result: { size: 28, line: 36, isBold: true },
  heading: { size: 24, line: 32, isBold: true },
  title: { size: 18, line: 26, isBold: true },
  say: { size: 18, line: 26, isBold: false },
  strong: { size: 16, line: 24, isBold: true },
  body: { size: 16, line: 24, isBold: false },
} as const;

export type TextKind = keyof typeof text;
