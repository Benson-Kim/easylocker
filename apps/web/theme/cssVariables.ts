import { breakpoint, color, font, measure, radius, size, space, tone } from "./tokens";

const PREFIX = "--el";
const UNITLESS = new Set(["regular", "bold"]);

function kebab(name: string): string {
  return name.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`);
}

function declarations(path: string, value: object): string[] {
  return Object.entries(value).flatMap(([key, entry]: [string, unknown]) => {
    const name = `${path}-${kebab(key)}`;
    if (typeof entry === "object" && entry !== null) return declarations(name, entry);
    const text = typeof entry === "number" && !UNITLESS.has(key) ? `${entry}px` : String(entry);
    return [`${name}:${text}`];
  });
}

const fixed = [
  ...declarations(`${PREFIX}-color`, color),
  ...declarations(`${PREFIX}-tone`, tone),
  ...declarations(`${PREFIX}-font`, font),
  ...declarations(`${PREFIX}-space`, space),
  ...declarations(`${PREFIX}-radius`, radius),
  ...declarations(`${PREFIX}-size`, size),
  ...declarations(`${PREFIX}-measure`, measure),
];

const phoneShell = [
  `${PREFIX}-shell-top-bar:${size.topBar}px`,
  `${PREFIX}-shell-top-bar-inline:${space.md}px`,
  `${PREFIX}-shell-page-block:${space.md}px`,
  `${PREFIX}-shell-page-inline:${space.md}px`,
  `${PREFIX}-shell-page-gap:${space.md}px`,
  `${PREFIX}-shell-title-size:${font.heading.size}px`,
  `${PREFIX}-shell-title-line:${font.heading.line}px`,
  `${PREFIX}-shell-phone-flex:flex`,
  `${PREFIX}-shell-bar-position:sticky`,
  `${PREFIX}-shell-bars:1`,
  `${PREFIX}-bar-nav:${size.bottomNav}px`,
  `${PREFIX}-bar-action:0px`,
  `${PREFIX}-shell-wide-flex:none`,
  `${PREFIX}-shell-wide-block:none`,
  `${PREFIX}-shell-action-width:100%`,
  `${PREFIX}-shell-row:column`,
  `${PREFIX}-shell-option-basis:auto`,
  `${PREFIX}-shell-half:auto`,
  `${PREFIX}-shell-filter-columns:minmax(0,1fr)`,
  `${PREFIX}-shell-search-span:auto`,
  `${PREFIX}-shell-choice-columns:minmax(0,1fr)`,
  `${PREFIX}-shell-header-align:stretch`,
  `${PREFIX}-shell-action-align:stretch`,
  `${PREFIX}-shell-aside-basis:auto`,
  `${PREFIX}-shell-main-basis:auto`,
  `${PREFIX}-shell-controls-width:100%`,
];

const wideShell = [
  `${PREFIX}-shell-top-bar:${size.topBarWide}px`,
  `${PREFIX}-shell-top-bar-inline:${space.xl}px`,
  `${PREFIX}-shell-page-block:${space.xl}px`,
  `${PREFIX}-shell-page-inline:${space.xxl}px`,
  `${PREFIX}-shell-page-gap:${space.lg}px`,
  `${PREFIX}-shell-title-size:${font.display.size}px`,
  `${PREFIX}-shell-title-line:${font.display.line}px`,
  `${PREFIX}-shell-phone-flex:none`,
  `${PREFIX}-shell-bars:0`,
  `${PREFIX}-shell-wide-flex:flex`,
  `${PREFIX}-shell-wide-block:block`,
  `${PREFIX}-shell-action-width:auto`,
  `${PREFIX}-shell-row:row`,
  `${PREFIX}-shell-option-basis:0%`,
  `${PREFIX}-shell-half:40%`,
  `${PREFIX}-shell-filter-columns:repeat(4,minmax(0,1fr))`,
  `${PREFIX}-shell-search-span:span 2`,
  `${PREFIX}-shell-choice-columns:repeat(2,minmax(0,1fr))`,
  `${PREFIX}-shell-header-align:center`,
  `${PREFIX}-shell-action-align:flex-start`,
  `${PREFIX}-shell-aside-basis:${measure.asideWidth}px`,
  `${PREFIX}-shell-main-basis:${measure.mainWidth}px`,
  `${PREFIX}-shell-controls-width:${measure.controlsWidth}px`,
];

/** Zoomed in, or with a keyboard open, bars that stay in view would leave no room for the page. */
const lowShell = [`${PREFIX}-shell-bar-position:static`, `${PREFIX}-shell-bars:0`];

export const wideMediaQuery = `(min-width: ${breakpoint.wide}px)`;

/** Custom properties for our own stylesheets, so tokens.ts stays the only place with literals. */
export const cssVariables = [
  `:root{${[...fixed, ...phoneShell].join(";")}}`,
  `@media ${wideMediaQuery}{:root{${wideShell.join(";")}}}`,
  `@media (max-height: ${breakpoint.low}px){:root{${lowShell.join(";")}}}`,
].join("");
