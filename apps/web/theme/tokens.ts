export const color = {
  ink: "#17203A",
  inkHover: "#2B3A63",
  inkPressed: "#0B1124",
  brand: "#FFC629",
  brandSoft: "#FFF3CC",
  link: "#0B57A4",
  linkHover: "#08417B",
  linkPressed: "#062F59",
  focus: "#0B57A4",
  errorHover: "#8A0F15",
  errorPressed: "#6E0B10",
  text: "#17203A",
  textSecondary: "#475069",
  textMuted: "#5C667A",
  onDark: "#FFFFFF",
  page: "#F3F5F8",
  surface: "#FFFFFF",
  surfaceSunk: "#E9ECF2",
  controlBorder: "#737D93",
  divider: "#D5DAE3",
  mask: "rgba(11, 17, 36, 0.6)",
} as const;

export interface ToneColours {
  text: string;
  fill: string;
  edge: string;
  edgeWidth: number;
  edgeStyle: "solid" | "dashed";
}

export const tone = {
  neutral: {
    text: "#3D465C",
    fill: "#EEF0F4",
    edge: "#737D93",
    edgeWidth: 1,
    edgeStyle: "solid",
  },
  moving: { text: "#0B4A8C", fill: "#E4EFFB", edge: "#3D7CBF", edgeWidth: 1, edgeStyle: "solid" },
  collect: {
    text: "#FFFFFF",
    fill: "#0B4A8C",
    edge: "#0B4A8C",
    edgeWidth: 1,
    edgeStyle: "solid",
  },
  done: { text: "#0A5C35", fill: "#E1F4E9", edge: "#2E8B5C", edgeWidth: 1, edgeStyle: "solid" },
  attention: {
    text: "#7A4100",
    fill: "#FFF0D6",
    edge: "#B86E00",
    edgeWidth: 1,
    edgeStyle: "solid",
  },
  failed: { text: "#A3131A", fill: "#FDE9E9", edge: "#C9353B", edgeWidth: 1, edgeStyle: "solid" },
  unknown: {
    text: "#5B2A86",
    fill: "#FFFFFF",
    edge: "#7B45AB",
    edgeWidth: 2,
    edgeStyle: "dashed",
  },
} as const satisfies Record<string, ToneColours>;

export type Tone = keyof typeof tone;

export const font = {
  family: "'Atkinson Hyperlegible', system-ui, -apple-system, Roboto, sans-serif",
  regular: 400,
  bold: 700,
  display: { size: 28, line: 36 },
  heading: { size: 24, line: 32 },
  title: { size: 20, line: 28 },
  lead: { size: 18, line: 26 },
  body: { size: 16, line: 24 },
  small: { size: 14, line: 20 },
  codeSpacing: "0.04em",
} as const;

export const space = {
  xxs: 4,
  xs: 8,
  sm: 12,
  md: 16,
  lg: 20,
  xl: 24,
  xxl: 32,
  xxxl: 48,
} as const;

export const radius = { tag: 6, control: 8, card: 12 } as const;

export const size = {
  touch: 44,
  button: 48,
  buttonLarge: 56,
  input: 48,
  choice: 24,
  icon: 20,
  tag: 28,
  topBar: 56,
  topBarWide: 64,
  bottomNav: 64,
  sideNav: 248,
} as const;

/** `low` is the height under which bars no longer stay in view. */
export const breakpoint = { wide: 992, low: 480 } as const;

/** Read off the boards; the Tokens page gives these no name. */
export const measure = {
  iconTiny: 14,
  iconSmall: 16,
  iconTab: 22,
  iconNotice: 24,
  iconPage: 48,
  tagGap: 6,
  avatar: 32,
  avatarLarge: 36,
  photo: 88,
  tabPillWidth: 56,
  tabPillHeight: 28,
  choiceRow: 60,
  radioDot: 10,
  dialogWidth: 480,
  messageWidth: 420,
  cardWidth: 640,
  formWidth: 720,
  asideWidth: 360,
  /** Below this a comparison of two sides does not fit beside the narrow column. */
  mainWidth: 500,
  phoneWidth: 360,
  phoneHeight: 760,
  tabletWidth: 768,
  desktopWidth: 1280,
  controlsWidth: 300,
  edge: 1,
  edgeStrong: 2,
  focusRing: 3,
  focusOffset: 2,
} as const;
