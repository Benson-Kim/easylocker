import {
  Children,
  Fragment,
  isValidElement,
  type ReactNode,
  useEffect,
  useMemo,
  useState,
} from "react";
import { Modal, Pressable, ScrollView, TextInput, useWindowDimensions, View } from "react-native";
import { SafeAreaView, useSafeAreaInsets } from "react-native-safe-area-context";

import type { MessageKey } from "../i18n/messages";
import { type Language, type PlainKey, translator, useText } from "../i18n/translate";
import { color, font, radius, size, space, text, type Tone, tone } from "../theme/tokens";
import {
  Button,
  Card,
  Icon,
  Tag,
  useIsTight,
  useOnePress,
  useTextScale,
  Words,
  Notice,
} from "./basics";
import { lookOf, stateLooks } from "./answers";
import type { RecordState } from "../work/recordState";
import type { IconName } from "./icons";
import { Shell } from "./shell";
import type { SyncWords } from "./syncWords";
import { useHardwareBack } from "./useHardwareBack";

export type RiderTab = "today" | "holding" | "jobs" | "more";
export type ShopTab = "today" | "parcels" | "riders" | "more";
export type Tab = RiderTab | ShopTab;

export interface TabItem {
  readonly tab: Tab;
  readonly icon: IconName;
  readonly label: PlainKey;
}

const riderTabs: readonly TabItem[] = [
  { tab: "today", icon: "home", label: "tab.today" },
  { tab: "holding", icon: "box", label: "tab.holding" },
  { tab: "jobs", icon: "list", label: "tab.jobs" },
  { tab: "more", icon: "menu", label: "tab.more" },
];

export const SHOP_TABS: readonly TabItem[] = [
  { tab: "today", icon: "home", label: "tab.today" },
  { tab: "parcels", icon: "box", label: "tab.parcels" },
  { tab: "riders", icon: "vehicle", label: "tab.riders" },
  { tab: "more", icon: "menu", label: "tab.more" },
];

export interface ScreenProps {
  readonly title: string;
  readonly step?: string | null;
  readonly children: ReactNode;
  readonly footer?: ReactNode;
  /** The number pad. It never scrolls, so every key and what was typed are always in view. */
  readonly pad?: ReactNode;
  /** Null where leaving by the arrow would lose something: the buttons say what is possible. */
  readonly onBack?: (() => void) | null;
  readonly tab?: Tab;
  /** Before sign-in there is nothing to say about sending. */
  readonly hasSync?: boolean;
  /** The help page itself. Every other screen of a rider leads to it. */
  readonly isHelp?: boolean;
}

/** Four names share the width of the phone, and a longer one gets more of it. */
const LONG_LABEL = 9;

/** Beside the initials, Help and the bell there is little room, and a long word would be cut. */
const tabTitle = (title: string) =>
  Math.max(...title.split(" ").map(({ length }) => length)) > LONG_LABEL ? 1.1 : 1.4;

const underlined = { textDecorationLine: "underline" } as const;

const MOST_FOR_BUTTONS = 0.4;

const isGroup = isValidElement<{ readonly children?: ReactNode }>;

/** The main button first, then the others, also when they come as one group. */
function buttonsOf(footer: ReactNode): readonly [ReactNode, readonly ReactNode[]] {
  const all = isGroup(footer) && footer.type === Fragment ? footer.props.children : footer;
  const [main, ...others] = Children.toArray(all);
  return [main, others];
}

/** The frame of every screen: where I am, whether my work is sent, the work, and what to press. */
export function Screen(props: ScreenProps) {
  const { title, step, children, footer, onBack, tab, hasSync = true, isHelp = false } = props;
  const { pad } = props;
  const shell = Shell.use();
  const { t } = useText();
  const isTight = useIsTight();
  /** While someone types on a small screen, the keys need the room. The next page says it again. */
  const isCrowded = isTight && pad !== undefined;
  const { leaveTab } = shell;
  const hardwareBack = useMemo(() => {
    if (onBack) {
      return () => {
        onBack();
        return true;
      };
    }
    return tab ? () => leaveTab(tab) : null;
  }, [onBack, tab, leaveTab]);
  useHardwareBack(hardwareBack);
  const { height } = useWindowDimensions();
  /** Large letters can make the buttons fill the screen. Then only the main one stays below. */
  const [isTall, setTall] = useState(false);
  const [main, others] = buttonsOf(footer);
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: color.ink }}>
      {shell.mark}
      <View
        style={{
          minHeight: size.topBar,
          backgroundColor: color.ink,
          flexDirection: "row",
          alignItems: "center",
          gap: space.xs,
          paddingVertical: 6,
          paddingLeft: onBack ? space.xxs : space.md,
          paddingRight: space.xs,
        }}
      >
        {onBack && <BarButton icon="back" label={t("bar.back")} onPress={onBack} />}
        {tab && shell.initials !== "" && (
          <View
            aria-hidden
            style={{
              minWidth: 36,
              height: 36,
              borderRadius: 6,
              backgroundColor: color.brand,
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <Words kind="strong" most={1.2}>
              {shell.initials}
            </Words>
          </View>
        )}
        <View style={{ flex: 1 }}>
          <Words
            kind="strong"
            tint={color.onDark}
            isHeading={!tab}
            most={tab ? tabTitle(title) : 1.4}
          >
            {title}
          </Words>
          {step ? (
            <Words tint={color.onDark} most={isCrowded ? 1.2 : 1.6}>
              {step}
            </Words>
          ) : null}
        </View>
        {hasSync && !isHelp && (
          <Pressable
            accessibilityRole="button"
            onPress={shell.openHelp}
            style={{
              minHeight: size.touch,
              justifyContent: "center",
              paddingHorizontal: space.sm,
              borderWidth: 1,
              borderColor: color.onDark,
              borderRadius: radius.control,
            }}
          >
            <Words kind="strong" tint={color.onDark} most={1.4}>
              {t("bar.help")}
            </Words>
          </Pressable>
        )}
        {tab && (
          <BarButton
            icon="bell"
            label={t("bar.notices", { n: shell.newNotices })}
            onPress={shell.openNotices}
          />
        )}
        {!hasSync && shell.otherLanguage && (
          <Pressable
            accessibilityRole="button"
            onPress={shell.otherLanguage.choose}
            style={{ minHeight: size.touch, justifyContent: "center", padding: space.xs }}
          >
            <Words tint={color.onDark} style={underlined} most={1.6}>
              {shell.otherLanguage.name}
            </Words>
          </Pressable>
        )}
      </View>
      {shell.duty && hasSync && !isCrowded && <DutyLine {...shell.duty} />}
      {hasSync && !isCrowded && <SyncLine words={shell.sync} onPress={shell.openRecords} />}
      <ScrollView
        style={{ flex: 1, backgroundColor: color.page }}
        contentContainerStyle={{
          paddingHorizontal: space.md,
          paddingVertical: isTight ? space.sm : space.md,
          gap: isTight ? space.sm : 14,
        }}
        keyboardShouldPersistTaps="handled"
      >
        {children}
        {isTall && others}
      </ScrollView>
      {pad}
      {main !== undefined && (
        <View
          onLayout={({ nativeEvent }) => {
            if (nativeEvent.layout.height > height * MOST_FOR_BUTTONS) setTall(true);
          }}
          style={{
            backgroundColor: color.surface,
            borderTopWidth: 1,
            borderTopColor: color.divider,
            paddingVertical: isCrowded ? space.xs : space.sm,
            paddingHorizontal: space.md,
            gap: space.xs,
          }}
        >
          {main}
          {!isTall && others}
        </View>
      )}
      {tab && <BottomNav current={tab} onOpen={shell.openTab} />}
    </SafeAreaView>
  );
}

function BarButton(props: {
  readonly icon: IconName;
  readonly label: string;
  readonly onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={props.label}
      onPress={props.onPress}
      style={{
        width: size.touch,
        height: size.touch,
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <Icon name={props.icon} tint={color.onDark} px={size.iconLarge} />
    </Pressable>
  );
}

function DutyLine(props: { readonly words: string; readonly onChange: () => void }) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={props.onChange}
      style={{
        minHeight: size.touch,
        flexDirection: "row",
        alignItems: "center",
        gap: 10,
        paddingHorizontal: space.md,
        backgroundColor: color.brandSoft,
        borderBottomWidth: 1,
        borderBottomColor: color.brand,
      }}
    >
      <Icon name="person" />
      <Words kind="strong" style={{ flex: 1 }} most={1.4}>
        {props.words}
      </Words>
      <Icon name="next" px={14} />
    </Pressable>
  );
}

export function SyncLine(props: { readonly words: SyncWords; readonly onPress: () => void }) {
  const { tone: name, icon, words } = props.words;
  const look = name === null ? null : tone[name];
  return (
    <Pressable
      accessibilityRole="button"
      onPress={props.onPress}
      style={{
        minHeight: size.touch,
        flexDirection: "row",
        alignItems: "center",
        gap: 10,
        paddingVertical: space.xs,
        paddingHorizontal: space.md,
        backgroundColor: look?.fill ?? color.surface,
        borderBottomWidth: 1,
        borderBottomColor: look?.edge ?? color.divider,
      }}
    >
      <Icon name={icon} tint={look?.mark ?? color.text} />
      <Words
        kind={look ? "strong" : "body"}
        tint={look?.text ?? color.text}
        style={{ flex: 1 }}
        most={1.6}
      >
        {words}
      </Words>
      <Icon name="next" px={14} />
    </Pressable>
  );
}

function BottomNav(props: { readonly current: Tab; readonly onOpen: (tab: Tab) => void }) {
  const { t } = useText();
  const { tabs = riderTabs } = Shell.use();
  return (
    <View
      accessibilityRole="tablist"
      style={{
        flexDirection: "row",
        backgroundColor: color.surface,
        borderTopWidth: 1,
        borderTopColor: color.divider,
      }}
    >
      {tabs.map(({ tab, icon, label }) => {
        const isCurrent = tab === props.current;
        return (
          <Pressable
            key={tab}
            accessibilityRole="tab"
            accessibilityLabel={t(label)}
            accessibilityState={{ selected: isCurrent }}
            onPress={() => props.onOpen(tab)}
            style={{
              flexGrow: 1,
              flexShrink: 1,
              minWidth: 72,
              minHeight: 64,
              alignItems: "center",
              justifyContent: "center",
              gap: 2,
            }}
          >
            <View
              style={{
                width: 56,
                height: 28,
                borderRadius: 14,
                alignItems: "center",
                justifyContent: "center",
                backgroundColor: isCurrent ? color.brand : "transparent",
              }}
            >
              <Icon name={icon} px={22} />
            </View>
            <Words
              kind={isCurrent ? "strong" : "body"}
              isCentred
              most={t(label).length > LONG_LABEL ? 1 : 1.25}
            >
              {t(label)}
            </Words>
          </Pressable>
        );
      })}
    </View>
  );
}

/** The result of what was just done. The word is always there; sound and colour only help. */
export function Result(props: {
  readonly tone: Tone;
  readonly icon: IconName;
  readonly title: string;
  readonly line?: string | null;
  /** What the server said about the record of it. A refused one is never shown as done. */
  readonly answer?: RecordState | null;
}) {
  const { answer = null } = props;
  const isRefused = answer === "REFUSED";
  const look = tone[isRefused ? "failed" : props.tone];
  const { t } = useText();
  const result = (
    <View
      style={{
        alignItems: "center",
        gap: space.xs,
        padding: space.md,
        backgroundColor: look.fill,
        borderWidth: 2,
        borderColor: look.edge,
        borderStyle: look.isDashed ? "dashed" : "solid",
        borderRadius: radius.card,
      }}
    >
      <Icon name={isRefused ? "wrong" : props.icon} tint={look.mark} px={size.iconResult} />
      <Words kind="result" isCentred isHeading isAnnounced>
        {props.title}
      </Words>
      {props.line ? <Words isCentred>{props.line}</Words> : null}
      {answer !== null && <Tag isCentred {...lookOf(answer)} label={t(stateLooks[answer].label)} />}
    </View>
  );
  return isRefused ? (
    <>
      {result}
      <Notice tone="failed" icon="phone" title={t("answer.refused")} isAnnounced>
        {t("answer.refused.line")}
      </Notice>
    </>
  ) : (
    result
  );
}

/** Words for the other person. They can be shown in both languages to someone who cannot hear. */
export function Say(props: {
  readonly to: "customer" | "seller";
  readonly words: (language: Language) => string;
}) {
  const { t, language } = useText();
  const { mark } = Shell.use();
  const [isShown, setShown] = useState(false);
  return (
    <View
      style={{
        padding: space.sm,
        paddingLeft: space.md,
        gap: space.xs,
        backgroundColor: color.brandSoft,
        borderLeftWidth: 4,
        borderLeftColor: color.brand,
      }}
    >
      <View style={{ flexDirection: "row", gap: space.xs, alignItems: "center" }}>
        <Icon name="say" />
        <Words kind="strong">{t(props.to === "seller" ? "say.seller" : "say.customer")}</Words>
      </View>
      <Words kind="say">{`“${props.words(language)}”`}</Words>
      <Button kind="link" icon="eye" label={t("say.show")} onPress={() => setShown(true)} />
      <Modal visible={isShown} onRequestClose={() => setShown(false)} animationType="none">
        <SafeAreaView style={{ flex: 1, backgroundColor: color.brandSoft }}>
          {mark}
          <ScrollView contentContainerStyle={{ padding: space.xl, gap: space.xxl }}>
            <Words kind="number">{props.words("sw")}</Words>
            <Words kind="number">{props.words("en")}</Words>
          </ScrollView>
          <View style={{ padding: space.md }}>
            <Button label={t("say.close")} onPress={() => setShown(false)} />
          </View>
        </SafeAreaView>
      </Modal>
    </View>
  );
}

export function sayIn<Key extends MessageKey>(key: Key, values?: object) {
  return (language: Language) =>
    (translator(language) as (key: MessageKey, values?: object) => string)(key, values);
}

export interface DigitPadProps {
  readonly length: number;
  readonly value: string;
  readonly onChange: (value: string) => void;
  readonly isBad?: boolean;
  readonly isChecking?: boolean;
  /** What was typed, in words of its own. Left out for anything that proves who someone is. */
  readonly shown?: string;
  /** Who holds the phone and who types. */
  readonly how?: string;
}

const ROWS = 4;
const KEY_GAP = 6;

/** Keys as high as the screen allows, and never too low for a thumb. */
export function keyHeight(screenHeight: number, textScale: number): number {
  const taken = textScale > 1.3 ? 540 : 430;
  const room = Math.floor((screenHeight - taken) / ROWS);
  return Math.min(size.key, Math.max(size.touch, room));
}

const KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"] as const;

/** The app's own keys: large, and no keyboard that could remember or suggest a code. */
export function DigitPad(props: DigitPadProps) {
  const { length, value, onChange, isBad = false, isChecking = false, shown } = props;
  const { t } = useText();
  const isTight = useIsTight();
  const { height } = useWindowDimensions();
  const { top, bottom } = useSafeAreaInsets();
  const high = keyHeight(height - top - bottom, useTextScale());
  const count = t("pad.typed", { n: value.length, of: length });
  const add = (digit: string) => value.length < length && onChange(value + digit);
  return (
    <View
      style={{
        gap: isTight ? KEY_GAP : space.sm,
        paddingHorizontal: space.md,
        paddingVertical: isTight ? KEY_GAP : space.sm,
        backgroundColor: color.page,
      }}
    >
      {shown === undefined ? (
        <View
          accessible
          accessibilityLabel={count}
          accessibilityLiveRegion="polite"
          style={{ flexDirection: "row", justifyContent: "center", gap: 6 }}
        >
          {Array.from({ length }, (_, index) => {
            const isNext = index === value.length;
            const edge = isBad ? tone.failed.edge : isNext ? color.ink : color.controlBorder;
            return (
              <View
                key={index}
                style={{
                  width: 40,
                  height: isTight ? 44 : 52,
                  borderRadius: radius.control,
                  borderWidth: isNext ? 2 : 1,
                  borderColor: edge,
                  backgroundColor: color.surface,
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                {index < value.length && (
                  <View
                    style={{ width: 16, height: 16, borderRadius: 8, backgroundColor: color.ink }}
                  />
                )}
              </View>
            );
          })}
        </View>
      ) : (
        <View
          accessible
          accessibilityLabel={`${count} ${value.split("").join(" ")}`}
          style={{
            paddingVertical: space.xxs,
            borderRadius: radius.control,
            borderWidth: 2,
            borderColor: isBad ? tone.failed.edge : color.ink,
            backgroundColor: color.surface,
          }}
        >
          <Words kind="heading" isCentred most={1.4} style={{ fontVariant: ["tabular-nums"] }}>
            {shown}
          </Words>
        </View>
      )}
      <Words
        kind={props.how ? "strong" : "body"}
        isCentred
        isAnnounced={isChecking}
        most={isTight ? 1.4 : 1.6}
      >
        {isChecking ? t("pad.checking") : (props.how ?? count)}
      </Words>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: KEY_GAP }}>
        {KEYS.map((digit) => (
          <Key
            key={digit}
            label={digit}
            high={high}
            isDisabled={isChecking}
            onPress={() => add(digit)}
          />
        ))}
        <Key
          label={t("pad.clear")}
          isWord
          high={high}
          isDisabled={isChecking}
          onPress={() => onChange("")}
        />
        <Key label="0" high={high} isDisabled={isChecking} onPress={() => add("0")} />
        <Key
          label={t("pad.back")}
          icon="erase"
          high={high}
          isDisabled={isChecking}
          onPress={() => onChange(value.slice(0, -1))}
        />
      </View>
    </View>
  );
}

function Key(props: {
  readonly label: string;
  readonly onPress: () => void;
  readonly icon?: IconName;
  readonly isWord?: boolean;
  readonly high: number;
  readonly isDisabled: boolean;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={props.label}
      accessibilityState={{ disabled: props.isDisabled }}
      disabled={props.isDisabled}
      onPress={props.onPress}
      style={({ pressed }) => ({
        flexBasis: "31%",
        flexGrow: 1,
        height: props.high,
        borderRadius: radius.control,
        borderWidth: 1,
        borderColor: color.controlBorder,
        backgroundColor: pressed ? color.surfaceSunk : color.surface,
        alignItems: "center",
        justifyContent: "center",
        opacity: props.isDisabled ? 0.5 : 1,
      })}
    >
      {props.icon ? (
        <Icon name={props.icon} px={size.iconLarge} />
      ) : (
        <Words kind={props.isWord ? "strong" : "result"} most={props.isWord ? 1.4 : 1.25}>
          {props.label}
        </Words>
      )}
    </Pressable>
  );
}

export function BigFact(props: { readonly label: string; readonly value: string }) {
  return (
    <Card edge={color.ink} isStrong>
      <Words isCentred>{props.label}</Words>
      <Words kind="number" isCentred>
        {props.value}
      </Words>
    </Card>
  );
}

export function Reference(props: {
  readonly label?: string;
  readonly code: string;
  readonly line: string;
}) {
  const { t } = useText();
  return (
    <Card>
      <Words>{props.label ?? t("reference.label")}</Words>
      <Words kind="heading">{props.code}</Words>
      <Words tint={color.textSecondary}>{props.line}</Words>
    </Card>
  );
}

export function AsOf(props: { readonly words: string }) {
  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
      <Icon name="clock" tint={color.textSecondary} px={16} />
      <Words tint={color.textSecondary}>{props.words}</Words>
    </View>
  );
}

export function Field(props: {
  readonly label: string;
  readonly value: string;
  readonly onChange: (value: string) => void;
  readonly hint?: string;
  readonly problem?: string | null;
  readonly keyboard?: "phone-pad" | "decimal-pad" | "default";
  readonly isLong?: boolean;
  readonly isDisabled?: boolean;
}) {
  const scale = useTextScale();
  const edge = props.problem ? tone.failed.edge : color.controlBorder;
  return (
    <View style={{ gap: space.xxs }}>
      <Words kind="strong">{props.label}</Words>
      <TextInput
        accessibilityLabel={props.label}
        value={props.value}
        onChangeText={props.onChange}
        editable={!props.isDisabled}
        keyboardType={props.keyboard ?? "default"}
        multiline={props.isLong ?? false}
        autoCorrect={false}
        style={{
          minHeight: props.isLong ? 96 : size.button,
          borderWidth: props.problem ? 2 : 1,
          borderColor: edge,
          borderRadius: radius.control,
          backgroundColor: color.surface,
          paddingHorizontal: space.sm,
          paddingVertical: space.xs,
          color: color.text,
          fontFamily: font.regular,
          fontSize: text.say.size * Math.min(scale, 1),
          textAlignVertical: props.isLong ? "top" : "center",
        }}
      />
      {props.problem ? (
        <Words tint={tone.failed.text} isAnnounced>
          {props.problem}
        </Words>
      ) : (
        props.hint !== undefined && <Words tint={color.textSecondary}>{props.hint}</Words>
      )}
    </View>
  );
}

/** Reads again now and then, so that a time on the screen does not stand still. */
export function useTick<Value>(read: () => Value, everyMs: number): Value {
  const [value, setValue] = useState(read);
  useEffect(() => {
    const handle = setInterval(() => setValue(read()), everyMs);
    return () => clearInterval(handle);
  }, [read, everyMs]);
  return value;
}

export function CountCard(props: {
  readonly count: number;
  readonly title: string;
  readonly line: string;
  readonly onPress: () => void;
}) {
  const { press } = useOnePress(props.onPress);
  const isLarge = useTextScale() > 1.3;
  return (
    <Pressable
      accessibilityRole="button"
      onPress={press}
      style={{
        minHeight: 88,
        flexDirection: "row",
        flexWrap: isLarge ? "wrap" : "nowrap",
        alignItems: "center",
        gap: isLarge ? space.xxs : space.md,
        padding: space.md,
        backgroundColor: color.surface,
        borderWidth: 2,
        borderColor: color.ink,
        borderRadius: radius.card,
      }}
    >
      <Words kind="fact" most={1.4}>
        {props.count}
      </Words>
      <View style={isLarge ? { width: "100%" } : { flex: 1 }}>
        <Words kind="title">{props.title}</Words>
        <Words>{props.line}</Words>
      </View>
      {!isLarge && <Icon name="next" px={16} />}
    </Pressable>
  );
}
