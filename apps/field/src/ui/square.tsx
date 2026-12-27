import encodeQR from "qr";
import { useMemo } from "react";
import { useWindowDimensions, View } from "react-native";
import Svg, { Path } from "react-native-svg";

import { color } from "../theme/tokens";

/** With the one that the drawing has already, four empty cells, as the norm asks. */
const EDGE = 3;
const LARGEST = 300;

/** A square code, as large as the screen lets it be, on white with an empty edge all round. */
export function Square(props: { readonly text: string; readonly label: string }) {
  const { width, height } = useWindowDimensions();
  const { path, cells } = useMemo(() => {
    const rows = encodeQR(props.text, "raw", { border: 1, ecc: "low" });
    const dark = rows.flatMap((row, y) =>
      row.flatMap((isDark, x) => (isDark ? [`M${x + EDGE} ${y + EDGE}h1v1h-1z`] : [])),
    );
    return { path: dark.join(""), cells: rows.length + 2 * EDGE };
  }, [props.text]);
  const px = Math.min(LARGEST, width - 48, Math.round(height * 0.44));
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
