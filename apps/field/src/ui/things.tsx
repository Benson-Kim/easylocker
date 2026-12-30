import { View } from "react-native";
import Svg, { Line, Path, Rect } from "react-native-svg";

import { color } from "../theme/tokens";
import type { Thing } from "../work/sizes";

const INK = { stroke: color.ink, strokeWidth: 2, strokeLinejoin: "round" } as const;
const PAPER = { ...INK, fill: color.surface } as const;
const WARM = { ...INK, fill: color.brandSoft } as const;

function Book() {
  return (
    <>
      <Path d="M34 62 L58 56 L86 62 L62 69 Z" {...WARM} />
      <Path d="M34 62 L34 67 L62 74 L62 69 Z" {...PAPER} />
      <Path d="M62 69 L62 74 L86 67 L86 62 Z" {...PAPER} />
      <Line x1={42} y1={62} x2={58} y2={58} {...INK} />
    </>
  );
}

function ShoeBox() {
  return (
    <>
      <Path d="M26 48 L58 40 L94 48 L62 57 Z" {...WARM} />
      <Path d="M26 48 L26 56 L62 65 L62 57 Z" {...WARM} />
      <Path d="M62 57 L62 65 L94 56 L94 48 Z" {...WARM} />
      <Path d="M28 57 L28 68 L62 77 L62 65 Z" {...PAPER} />
      <Path d="M62 65 L62 77 L92 68 L92 57 Z" {...PAPER} />
    </>
  );
}

const BOTTLES = [30, 41, 52, 63, 74, 85];

/** Its necks show above the edge, which is how everyone knows it. */
function Crate() {
  return (
    <>
      {BOTTLES.map((x) => (
        <Path key={x} d={`M${x} 40 L${x} 24 L${x + 5} 24 L${x + 5} 40 Z`} {...PAPER} />
      ))}
      <Rect x={22} y={38} width={76} height={38} rx={3} {...WARM} />
      <Rect x={48} y={46} width={24} height={7} rx={3} {...PAPER} />
      <Line x1={22} y1={62} x2={98} y2={62} {...INK} />
    </>
  );
}

function Suitcase() {
  return (
    <>
      <Path d="M48 14 L48 6 L72 6 L72 14" fill="none" {...INK} />
      <Rect x={14} y={14} width={92} height={60} rx={6} {...WARM} />
      <Line x1={34} y1={14} x2={34} y2={74} {...INK} />
      <Line x1={86} y1={14} x2={86} y2={74} {...INK} />
      <Rect x={22} y={74} width={10} height={4} {...PAPER} />
      <Rect x={88} y={74} width={10} height={4} {...PAPER} />
    </>
  );
}

const drawings = { BOOK: Book, SHOEBOX: ShoeBox, CRATE: Crate, SUITCASE: Suitcase } as const;

/** All four are drawn to one scale, so that the picture alone says which is larger. */
export function ThingPicture(props: { readonly thing: Thing }) {
  const Drawing = drawings[props.thing];
  return (
    <View aria-hidden>
      <Svg width={78} height={52} viewBox="0 0 120 80">
        <Drawing />
      </Svg>
    </View>
  );
}
