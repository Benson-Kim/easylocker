import encodeQR from "qr";
import { useMemo, useState } from "react";
import { Modal, useWindowDimensions, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Svg, { Path } from "react-native-svg";

import { useText } from "../i18n/translate";
import { color, space } from "../theme/tokens";
import { Button, useTextScale } from "./basics";
import { Shell } from "./shell";

/** With the one that the drawing has already, four empty cells, as the norm asks. */
const EDGE = 3;
const LARGEST = 300;
/** The button, the edges and the line of the demo. */
const AROUND = 220;

interface SquareProps {
  readonly text: string;
  readonly label: string;
}

/**
 * A square code between the words of a page. With large letters there is no room for all of it, and
 * no camera reads half of one, so then the button to the whole screen stands in its place.
 */
export function Square(props: SquareProps & { readonly startsLarge?: boolean }) {
  const { t } = useText();
  const { mark } = Shell.use();
  const { width, height } = useWindowDimensions();
  const hasLargeLetters = useTextScale() > 1.3;
  const [isLarge, setLarge] = useState(props.startsLarge ?? false);
  return (
    <>
      {!hasLargeLetters && (
        <Drawn {...props} px={Math.min(LARGEST, width - 48, Math.round(height * 0.44))} />
      )}
      <Button kind="second" icon="eye" label={t("square.large")} onPress={() => setLarge(true)} />
      <Modal visible={isLarge} onRequestClose={() => setLarge(false)} animationType="none">
        <SafeAreaView style={{ flex: 1, backgroundColor: color.surface }}>
          {mark}
          <View style={{ flex: 1, justifyContent: "center" }}>
            <Drawn {...props} px={Math.min(width - 16, height - AROUND)} />
          </View>
          <View style={{ padding: space.md }}>
            <Button label={t("say.close")} onPress={() => setLarge(false)} />
          </View>
        </SafeAreaView>
      </Modal>
    </>
  );
}

function Drawn(props: SquareProps & { readonly px: number }) {
  const { px } = props;
  const { path, cells } = useMemo(() => {
    const rows = encodeQR(props.text, "raw", { border: 1, ecc: "low" });
    const dark = rows.flatMap((row, y) =>
      row.flatMap((isDark, x) => (isDark ? [`M${x + EDGE} ${y + EDGE}h1v1h-1z`] : [])),
    );
    return { path: dark.join(""), cells: rows.length + 2 * EDGE };
  }, [props.text]);
  return (
    <View
      accessible
      accessibilityRole="image"
      accessibilityLabel={props.label}
      style={{ alignSelf: "center", backgroundColor: color.surface }}
    >
      <Svg width={px} height={px} viewBox={`0 0 ${cells} ${cells}`}>
        <Path d={path} fill="#000000" />
      </Svg>
    </View>
  );
}
