import { Children, createContext, type ReactNode, useContext, useRef, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  type StyleProp,
  Text,
  type TextStyle,
  useWindowDimensions,
  View,
  type ViewStyle,
} from "react-native";
import Svg, { Path } from "react-native-svg";

import {
  color,
  font,
  radius,
  size,
  space,
  text,
  type TextKind,
  type Tone,
  tone,
} from "../theme/tokens";
import { type IconName, icons } from "./icons";

/** Android scales the words itself. A browser does not, so the preview draws them larger here. */
export const DrawnScale = createContext(1);

/** How large the person has set their text, for layouts that must change with it. */
export function useTextScale(): number {
  const drawn = useContext(DrawnScale);
  const { fontScale } = useWindowDimensions();
  return Math.max(drawn, fontScale);
}

/** Words that are large already grow less, so that a long Swahili word is not cut in two. */
const MOST: Readonly<Partial<Record<TextKind, number>>> = {
  fact: 1.4,
  number: 1.5,
  result: 1.5,
  heading: 1.6,
  title: 1.7,
  say: 1.7,
};

const LOW_SCREEN = 700;

/** A small phone, or large words: what is pressed most has to stay in view. */
export function useIsTight(): boolean {
  const { height } = useWindowDimensions();
  return useTextScale() > 1.3 || height < LOW_SCREEN;
}

export interface WordsProps {
  readonly children: ReactNode;
  readonly kind?: TextKind;
  readonly tint?: string;
  readonly isCentred?: boolean;
  readonly isHeading?: boolean;
  /** Spoken as soon as it appears or changes. */
  readonly isAnnounced?: boolean;
  readonly most?: number;
  readonly style?: StyleProp<TextStyle>;
}

export function Words(props: WordsProps) {
  const { children, kind = "body", tint = color.text, isCentred, isHeading, style } = props;
  const most = props.most ?? MOST[kind];
  const drawn = Math.min(useContext(DrawnScale), most ?? Number.POSITIVE_INFINITY);
  const { size: fontSize, line, isBold } = text[kind];
  return (
    <Text
      {...(isHeading ? { accessibilityRole: "header" as const } : {})}
      {...(props.isAnnounced ? { accessibilityLiveRegion: "assertive" as const } : {})}
      {...(most === undefined ? {} : { maxFontSizeMultiplier: most })}
      style={[
        {
          color: tint,
          fontFamily: isBold ? font.bold : font.regular,
          fontSize: fontSize * drawn,
          lineHeight: line * drawn,
          flexShrink: 1,
        },
        isCentred && { textAlign: "center" },
        style,
      ]}
    >
      {children}
    </Text>
  );
}

export function Icon(props: {
  readonly name: IconName;
  readonly tint?: string;
  readonly px?: number;
}) {
  const { name, tint = color.text, px = size.icon } = props;
  const { box, path } = icons[name];
  return (
    <View aria-hidden style={{ flexShrink: 0 }}>
      <Svg width={px} height={px} viewBox={box}>
        <Path d={path} fill={tint} fillRule={name === "box" ? "evenodd" : "nonzero"} />
      </Svg>
    </View>
  );
}

/**
 * Runs one press at a time. A second press while the first is being stored does nothing, so a
 * double tap in the rain cannot do a thing twice.
 */
export function useOnePress(action: () => unknown) {
  const running = useRef(false);
  const [isBusy, setBusy] = useState(false);
  const press = async () => {
    if (running.current) return;
    running.current = true;
    const result = action();
    if (result instanceof Promise) {
      setBusy(true);
      try {
        await result;
      } finally {
        running.current = false;
        setBusy(false);
      }
    } else running.current = false;
  };
  return { isBusy, press: () => void press() };
}

export type ButtonKind = "main" | "second" | "danger" | "link";

export interface ButtonProps {
  readonly label: string;
  readonly onPress: () => unknown;
  readonly kind?: ButtonKind;
  readonly icon?: IconName;
  readonly isDisabled?: boolean;
  readonly hint?: string;
  readonly style?: StyleProp<ViewStyle>;
}

const looks = {
  main: { fill: color.ink, edge: color.ink, words: color.onDark, height: size.buttonLarge },
  second: {
    fill: color.surface,
    edge: color.controlBorder,
    words: color.text,
    height: size.button,
  },
  danger: {
    fill: color.surface,
    edge: tone.failed.edge,
    words: tone.failed.text,
    height: size.button,
  },
  link: { fill: "transparent", edge: "transparent", words: color.link, height: size.touch },
} as const;

export function Button(props: ButtonProps) {
  const { label, kind = "main", icon, isDisabled = false, hint, style } = props;
  const { isBusy, press } = useOnePress(props.onPress);
  const look = looks[kind];
  const words = isDisabled ? color.textDisabled : look.words;
  const rest = isDisabled ? { fill: color.surfaceSunk, edge: color.divider } : look;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: isDisabled, busy: isBusy }}
      {...(hint === undefined ? {} : { accessibilityHint: hint })}
      disabled={isDisabled}
      onPress={press}
      style={({ pressed }) => [
        {
          minHeight: look.height,
          paddingVertical: space.xs,
          paddingHorizontal: space.md,
          borderRadius: radius.control,
          borderWidth: 1,
          borderColor: rest.edge,
          backgroundColor: pressed && kind === "main" ? color.inkPressed : rest.fill,
          flexDirection: "row",
          alignItems: "center",
          justifyContent: "center",
          gap: space.xs,
          opacity: pressed && kind !== "main" ? 0.7 : 1,
        },
        style,
      ]}
    >
      {isBusy ? <ActivityIndicator color={words} /> : icon && <Icon name={icon} tint={words} />}
      <Words
        kind="strong"
        tint={words}
        isCentred
        style={kind === "link" ? { textDecorationLine: "underline" } : undefined}
      >
        {label}
      </Words>
    </Pressable>
  );
}

/** Two small answers side by side, or one under the other when the words are large. */
export function Pair(props: { readonly children: ReactNode }) {
  const isLarge = useTextScale() > 1.3;
  return (
    <View style={{ flexDirection: isLarge ? "column" : "row", gap: space.xs }}>
      {Children.toArray(props.children).map((child, index) => (
        <View key={index} style={isLarge ? undefined : { flex: 1 }}>
          {child}
        </View>
      ))}
    </View>
  );
}

export function Card(props: {
  readonly children: ReactNode;
  readonly title?: string;
  readonly edge?: string;
  readonly isStrong?: boolean;
}) {
  return (
    <View
      style={{
        backgroundColor: color.surface,
        borderColor: props.edge ?? color.divider,
        borderWidth: props.isStrong ? 2 : 1,
        borderRadius: radius.card,
        padding: space.md,
        gap: space.xs,
      }}
    >
      {props.title !== undefined && (
        <Words kind="title" isHeading>
          {props.title}
        </Words>
      )}
      {props.children}
    </View>
  );
}

export function Notice(props: {
  readonly tone: Tone;
  readonly icon: IconName;
  readonly title: string;
  readonly children?: ReactNode;
  readonly isAnnounced?: boolean;
}) {
  const look = tone[props.tone];
  return (
    <View
      style={{
        flexDirection: "row",
        gap: space.sm,
        padding: space.md,
        backgroundColor: look.fill,
        borderColor: look.edge,
        borderWidth: 1,
        borderRadius: radius.card,
      }}
    >
      <Icon name={props.icon} tint={look.mark} px={size.iconLarge} />
      <View style={{ flex: 1, gap: space.xxs }}>
        <Words kind="strong" tint={look.text} isAnnounced={props.isAnnounced ?? false}>
          {props.title}
        </Words>
        {typeof props.children === "string" ? <Words>{props.children}</Words> : props.children}
      </View>
    </View>
  );
}

export function Tag(props: {
  readonly tone: Tone;
  readonly icon: IconName;
  readonly label: string;
  readonly isCentred?: boolean;
}) {
  const look = tone[props.tone];
  return (
    <View
      style={{
        alignSelf: props.isCentred ? "center" : "flex-start",
        flexDirection: "row",
        alignItems: "center",
        gap: 6,
        paddingHorizontal: space.xs,
        paddingVertical: 2,
        borderRadius: radius.tag,
        backgroundColor: look.fill,
        borderColor: look.edge,
        borderWidth: look.isDashed ? 2 : 1,
        borderStyle: look.isDashed ? "dashed" : "solid",
      }}
    >
      <Icon name={props.icon} tint={look.mark} px={16} />
      <Words kind="strong" tint={look.text}>
        {props.label}
      </Words>
    </View>
  );
}

/** The longest word that names a fact in Swahili stays in one piece. */
const FACT_NAME = 130;

/** Names on the left and facts on the right, or one over the other when the words are large. */
export function Facts(props: { readonly rows: readonly (readonly [string, string] | null)[] }) {
  const isLarge = useTextScale() > 1.3;
  return (
    <View style={{ gap: space.xs }}>
      {props.rows.flatMap((row, index) =>
        row === null ? (
          []
        ) : (
          <View
            key={index}
            accessible
            style={{ flexDirection: isLarge ? "column" : "row", gap: isLarge ? 0 : space.sm }}
          >
            <Words tint={color.textSecondary} style={isLarge ? undefined : { width: FACT_NAME }}>
              {row[0]}
            </Words>
            <Words kind="strong" style={isLarge ? undefined : { flex: 1 }}>
              {row[1]}
            </Words>
          </View>
        ),
      )}
    </View>
  );
}

export function Points(props: {
  readonly items: readonly string[];
  readonly icon?: IconName;
  readonly isNumbered?: boolean;
}) {
  return (
    <View style={{ gap: space.sm }}>
      {props.items.map((item, index) => (
        <View key={index} accessible style={{ flexDirection: "row", gap: space.sm }}>
          {props.isNumbered ? (
            <View
              style={{
                minWidth: 28,
                minHeight: 28,
                paddingHorizontal: 6,
                borderRadius: 14,
                alignSelf: "flex-start",
                backgroundColor: color.ink,
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Words kind="strong" tint={color.onDark}>
                {index + 1}
              </Words>
            </View>
          ) : (
            <View style={{ paddingTop: 2 }}>
              <Icon name={props.icon ?? "tick"} />
            </View>
          )}
          <Words style={{ flex: 1 }}>{item}</Words>
        </View>
      ))}
    </View>
  );
}

export interface RowProps {
  readonly title: string;
  readonly line?: string | null;
  readonly icon?: IconName;
  readonly onPress: () => unknown;
  readonly isStrong?: boolean;
  readonly children?: ReactNode;
}

/** A whole card that opens something. */
export function Row(props: RowProps) {
  const { title, line, icon } = props;
  const { press } = useOnePress(props.onPress);
  const isLarge = useTextScale() > 1.6;
  return (
    <Pressable
      accessibilityRole="button"
      onPress={press}
      style={({ pressed }) => ({
        minHeight: 56,
        flexDirection: "row",
        alignItems: "center",
        gap: space.sm,
        paddingVertical: space.sm,
        paddingHorizontal: space.md,
        borderRadius: radius.card,
        borderWidth: props.isStrong ? 2 : 1,
        borderColor: props.isStrong ? color.ink : color.divider,
        backgroundColor: pressed ? color.surfaceSunk : color.surface,
      })}
    >
      {icon && !isLarge && <Icon name={icon} />}
      <View style={{ flex: 1, gap: 2 }}>
        <Words kind="strong">{title}</Words>
        {line ? <Words>{line}</Words> : null}
        {props.children}
      </View>
      <Icon name="next" px={14} />
    </Pressable>
  );
}

export interface ChoiceProps<Value extends string> {
  readonly options: readonly {
    readonly value: Value;
    readonly label: string;
    readonly line?: string;
    readonly icon?: IconName;
  }[];
  readonly value: Value | null;
  readonly onChange: (value: Value) => void;
}

/** One answer. Nothing is chosen in advance. */
export function Choice<Value extends string>(props: ChoiceProps<Value>) {
  return (
    <View accessibilityRole="radiogroup" style={{ gap: space.xs }}>
      {props.options.map(({ value, label, line, icon }) => {
        const isChosen = props.value === value;
        return (
          <Pressable
            key={value}
            accessibilityRole="radio"
            accessibilityState={{ checked: isChosen, selected: isChosen }}
            onPress={() => props.onChange(value)}
            style={{
              minHeight: 56,
              flexDirection: "row",
              alignItems: "center",
              gap: space.sm,
              padding: space.sm,
              borderRadius: radius.control,
              borderWidth: isChosen ? 2 : 1,
              borderColor: isChosen ? color.ink : color.controlBorder,
              backgroundColor: color.surface,
            }}
          >
            <Mark isOn={isChosen} isRound />
            {icon && <Icon name={icon} />}
            <View style={{ flex: 1 }}>
              <Words kind={isChosen ? "strong" : "body"}>{label}</Words>
              {line !== undefined && <Words tint={color.textSecondary}>{line}</Words>}
            </View>
          </Pressable>
        );
      })}
    </View>
  );
}

/** One answer out of a few pictures, two in a row. */
export function PictureChoice<Value extends string>(props: {
  readonly options: readonly {
    readonly value: Value;
    readonly label: string;
    readonly picture: ReactNode;
  }[];
  readonly value: Value | null;
  readonly onChange: (value: Value) => void;
}) {
  return (
    <View
      accessibilityRole="radiogroup"
      style={{ flexDirection: "row", flexWrap: "wrap", gap: space.xs }}
    >
      {props.options.map(({ value, label, picture }) => {
        const isChosen = props.value === value;
        return (
          <Pressable
            key={value}
            accessibilityRole="radio"
            accessibilityState={{ checked: isChosen, selected: isChosen }}
            onPress={() => props.onChange(value)}
            style={{
              flexBasis: "47%",
              flexGrow: 1,
              alignItems: "center",
              gap: space.xxs,
              padding: space.xs,
              borderRadius: radius.control,
              borderWidth: isChosen ? 3 : 1,
              borderColor: isChosen ? color.ink : color.controlBorder,
              backgroundColor: isChosen ? color.surfaceSunk : color.surface,
            }}
          >
            {picture}
            <Words kind={isChosen ? "strong" : "body"} isCentred most={1.6}>
              {label}
            </Words>
          </Pressable>
        );
      })}
    </View>
  );
}

function Mark(props: { readonly isOn: boolean; readonly isRound?: boolean }) {
  return (
    <View
      style={{
        width: 24,
        height: 24,
        borderRadius: props.isRound ? 12 : 4,
        borderWidth: 2,
        borderColor: props.isOn ? color.ink : color.controlBorder,
        backgroundColor: props.isOn ? color.ink : color.surface,
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      {props.isOn && <Icon name="tick" tint={color.onDark} px={16} />}
    </View>
  );
}

export function Check(props: {
  readonly label: string;
  readonly isOn: boolean;
  readonly onChange: (isOn: boolean) => void;
}) {
  return (
    <Pressable
      accessibilityRole="checkbox"
      accessibilityState={{ checked: props.isOn }}
      onPress={() => props.onChange(!props.isOn)}
      style={{ minHeight: size.touch, flexDirection: "row", alignItems: "center", gap: space.sm }}
    >
      <Mark isOn={props.isOn} />
      <Words style={{ flex: 1 }}>{props.label}</Words>
    </Pressable>
  );
}

export function Segments<Value extends string>(props: {
  readonly options: readonly { readonly value: Value; readonly label: string }[];
  readonly value: Value;
  readonly onChange: (value: Value) => void;
}) {
  return (
    <View
      accessibilityRole="tablist"
      style={{
        flexDirection: "row",
        flexWrap: "wrap",
        padding: 2,
        borderRadius: radius.control,
        borderWidth: 1,
        borderColor: color.controlBorder,
        backgroundColor: color.surfaceSunk,
      }}
    >
      {props.options.map(({ value, label }) => {
        const isChosen = value === props.value;
        return (
          <Pressable
            key={value}
            accessibilityRole="tab"
            accessibilityState={{ selected: isChosen }}
            onPress={() => props.onChange(value)}
            style={{
              flexGrow: 1,
              minHeight: size.touch,
              paddingHorizontal: space.sm,
              alignItems: "center",
              justifyContent: "center",
              borderRadius: radius.tag,
              borderWidth: 2,
              borderColor: isChosen ? color.ink : "transparent",
              backgroundColor: isChosen ? color.surface : "transparent",
            }}
          >
            <Words kind={isChosen ? "strong" : "body"}>{label}</Words>
          </Pressable>
        );
      })}
    </View>
  );
}
