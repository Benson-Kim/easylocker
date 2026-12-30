import type { ConfigProviderProps, ThemeConfig } from "antd";

import { breakpoint, color, font, measure, radius, size, space, tone } from "./tokens";

const px = (value: number) => `${value}px`;
const ratio = (step: { size: number; line: number }) => Number((step.line / step.size).toFixed(3));

const globalTokens = {
  colorPrimary: color.ink,
  colorPrimaryHover: color.inkHover,
  colorPrimaryActive: color.inkPressed,
  colorPrimaryBg: color.brandSoft,
  colorPrimaryBgHover: color.brandSoft,
  colorPrimaryBorder: color.focus,
  colorInfo: color.link,
  colorInfoBg: tone.moving.fill,
  colorInfoBorder: tone.moving.edge,
  colorInfoText: tone.moving.text,
  colorSuccess: tone.done.text,
  colorSuccessBg: tone.done.fill,
  colorSuccessBorder: tone.done.edge,
  colorSuccessText: tone.done.text,
  colorWarning: tone.attention.text,
  colorWarningBg: tone.attention.fill,
  colorWarningBorder: tone.attention.edge,
  colorWarningText: tone.attention.text,
  colorWarningOutline: tone.attention.edge,
  colorError: tone.failed.text,
  colorErrorBg: tone.failed.fill,
  colorErrorBorder: tone.failed.edge,
  colorErrorText: tone.failed.text,
  colorErrorHover: color.errorHover,
  colorErrorActive: color.errorPressed,
  colorErrorOutline: tone.failed.edge,
  colorLink: color.link,
  colorLinkHover: color.linkHover,
  colorLinkActive: color.linkPressed,
  linkDecoration: "underline",
  colorText: color.text,
  colorTextHeading: color.text,
  colorTextSecondary: color.textSecondary,
  colorTextDescription: color.textSecondary,
  colorTextTertiary: color.textMuted,
  colorTextPlaceholder: color.textMuted,
  colorTextQuaternary: color.textMuted,
  colorTextDisabled: color.textMuted,
  colorBgLayout: color.page,
  colorBgContainer: color.surface,
  colorBgElevated: color.surface,
  colorBgContainerDisabled: color.surfaceSunk,
  colorBgMask: color.mask,
  colorBorder: color.controlBorder,
  colorBorderSecondary: color.divider,
  colorBorderDisabled: color.divider,
  colorSplit: color.divider,
  controlItemBgActive: color.brandSoft,
  controlItemBgHover: color.page,
  fontFamily: font.family,
  fontWeightStrong: font.bold,
  fontSize: font.body.size,
  fontSizeSM: font.small.size,
  fontSizeLG: font.lead.size,
  fontSizeXL: font.title.size,
  fontSizeHeading1: font.display.size,
  fontSizeHeading2: font.heading.size,
  fontSizeHeading3: font.title.size,
  fontSizeHeading4: font.lead.size,
  fontSizeHeading5: font.body.size,
  lineHeight: ratio(font.body),
  lineHeightSM: ratio(font.small),
  lineHeightLG: ratio(font.lead),
  lineHeightHeading1: ratio(font.display),
  lineHeightHeading2: ratio(font.heading),
  lineHeightHeading3: ratio(font.title),
  lineHeightHeading4: ratio(font.lead),
  lineHeightHeading5: ratio(font.body),
  controlHeight: size.button,
  controlHeightLG: size.buttonLarge,
  controlHeightSM: size.touch,
  controlInteractiveSize: size.choice,
  borderRadius: radius.control,
  borderRadiusLG: radius.card,
  borderRadiusSM: radius.tag,
  paddingXXS: space.xxs,
  paddingXS: space.xs,
  paddingSM: space.sm,
  padding: space.md,
  paddingMD: space.lg,
  paddingLG: space.xl,
  paddingXL: space.xxl,
  lineWidthFocus: measure.focusRing,
  controlOutline: color.focus,
  screenLG: breakpoint.wide,
  screenLGMin: breakpoint.wide,
  screenMDMax: breakpoint.wide - 1,
  motion: false,
} satisfies ThemeConfig["token"];

const componentTokens = {
  Layout: {
    headerBg: color.ink,
    headerColor: color.onDark,
    headerHeight: size.topBar,
    headerPadding: `0 ${px(space.md)}`,
    siderBg: color.surface,
    bodyBg: color.page,
  },
  Menu: {
    itemHeight: size.button,
    iconSize: size.icon,
    itemBorderRadius: radius.control,
    itemMarginInline: space.xs,
    activeBarBorderWidth: 0,
    itemColor: color.text,
    itemHoverBg: color.page,
    itemHoverColor: color.text,
    itemActiveBg: color.brandSoft,
    itemSelectedBg: color.brand,
    itemSelectedColor: color.text,
  },
  Button: {
    fontWeight: font.bold,
    paddingInline: space.lg,
    primaryShadow: "none",
    defaultShadow: "none",
    dangerShadow: "none",
    defaultBorderColor: color.controlBorder,
    defaultColor: color.text,
  },
  Input: { activeBorderColor: color.focus, hoverBorderColor: color.text },
  Tag: { defaultBg: tone.neutral.fill, defaultColor: tone.neutral.text },
  Alert: {
    defaultPadding: `${px(space.sm)} ${px(space.md)}`,
    withDescriptionPadding: `${px(space.sm)} ${px(space.md)}`,
    withDescriptionIconSize: measure.iconNotice,
  },
  Skeleton: {
    gradientFromColor: color.divider,
    gradientToColor: color.divider,
    blockRadius: radius.tag,
  },
  Result: {
    iconFontSize: measure.iconPage,
    titleFontSize: font.title.size,
    subtitleFontSize: font.body.size,
  },
  Modal: { titleFontSize: font.title.size, titleLineHeight: ratio(font.title) },
  Drawer: { footerPaddingBlock: space.sm, footerPaddingInline: space.md },
  Segmented: {
    trackBg: color.surfaceSunk,
    trackPadding: space.xxs,
    itemColor: color.text,
    itemHoverColor: color.text,
    itemSelectedBg: color.surface,
    itemSelectedColor: color.text,
  },
  Radio: { radioSize: size.choice, dotSize: measure.radioDot },
  DatePicker: { cellWidth: size.touch, cellHeight: size.touch, textHeight: size.touch },
} satisfies ThemeConfig["components"];

export const antTheme: ThemeConfig = { token: globalTokens, components: componentTokens };

export const antThemeWide: ThemeConfig = {
  token: globalTokens,
  components: {
    ...componentTokens,
    Layout: { ...componentTokens.Layout, headerHeight: size.topBarWide },
  },
};

/** Blue focus is 2.2 to 1 on ink, so controls on the top bar focus in yellow. */
export const onInkTheme: ThemeConfig = { token: { colorPrimaryBorder: color.brand } };

const closeTarget = { width: size.touch, height: size.touch };

const BUTTON_HEIGHT = {
  small: size.touch,
  middle: size.button,
  medium: size.button,
  large: size.buttonLarge,
};

export const antConfig = {
  checkbox: { styles: { root: { minHeight: size.touch, alignItems: "center" } } },
  radio: { styles: { root: { minHeight: size.touch, alignItems: "center" } } },
  alert: { styles: { close: closeTarget } },
  drawer: { styles: { close: closeTarget } },
  button: {
    styles: ({ props }) => ({
      root: {
        height: "auto",
        minWidth: size.touch,
        minHeight: BUTTON_HEIGHT[props.size ?? "middle"],
        whiteSpace: "normal",
        textDecoration: props.type === "link" ? "underline" : "none",
      },
    }),
  },
} satisfies Pick<ConfigProviderProps, "checkbox" | "radio" | "alert" | "drawer" | "button">;
