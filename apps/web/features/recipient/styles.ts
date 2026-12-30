import { cssVariables } from "../../theme/cssVariables";
import { color, tone } from "../../theme/tokens";

const rules = `
*,::before,::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:var(--el-color-page);color:var(--el-color-text);font-family:var(--el-font-family);font-size:var(--el-font-body-size);line-height:var(--el-font-body-line);overflow-wrap:anywhere}
h1,h2,p,ul,ol,dl,dd,fieldset{margin:0;padding:0;border:0;min-width:0}
h1{font-size:var(--el-shell-title-size);line-height:var(--el-shell-title-line);text-wrap:pretty}
h2,.lead{font-size:var(--el-font-lead-size);line-height:var(--el-font-lead-line)}
li{list-style:none}
svg{flex:none;display:block;fill:currentColor;width:var(--el-size-icon);height:var(--el-size-icon)}
[hidden]{display:none!important}
a{color:var(--el-color-link)}
:focus-visible{outline:var(--el-measure-focus-ring) solid var(--el-color-focus);outline-offset:var(--el-measure-focus-offset)}
h1:focus,[data-arrive]:focus{outline:0}
.top,.foot{flex:none}
.top{background:var(--el-color-ink);color:var(--el-color-on-dark)}
.top :focus-visible{outline-color:var(--el-color-brand)}
.top a{color:inherit;min-height:var(--el-size-touch);padding:0 var(--el-space-xs);display:inline-flex;align-items:center}
.wide{width:100%;max-width:var(--el-measure-card-width);margin:0 auto;padding-left:var(--el-shell-top-bar-inline);padding-right:var(--el-shell-top-bar-inline)}
.top .wide{min-height:var(--el-shell-top-bar);display:flex;align-items:center;justify-content:space-between;gap:var(--el-space-xs)}
.name{font-size:var(--el-font-lead-size);font-weight:var(--el-font-bold)}
main{flex:1 1 auto;padding-top:var(--el-space-lg);padding-bottom:var(--el-space-md)}
main,.col{display:flex;flex-direction:column;gap:var(--el-space-md)}
.col{min-width:0}
.stack{gap:0}
.tight{gap:var(--el-space-sm)}
.near{gap:var(--el-space-xs)}
.close{gap:var(--el-space-xxs)}
.foot{background:var(--el-color-surface);border-top:var(--el-measure-edge) solid var(--el-color-divider)}
.foot a{min-height:var(--el-size-button-large);padding:var(--el-space-xs) 0;display:flex;align-items:center;gap:var(--el-space-sm);color:inherit;text-decoration:none}
.foot b{text-decoration:underline}
.foot svg,.note svg{width:var(--el-measure-icon-notice);height:var(--el-measure-icon-notice)}
.quiet,dt{color:var(--el-color-text-secondary)}
.typed{white-space:pre-line;overflow-wrap:anywhere}
.links{margin-top:auto;padding-top:var(--el-space-xs);display:flex;flex-wrap:wrap;gap:0 var(--el-space-lg)}
.link{min-height:var(--el-size-touch);display:inline-flex;align-items:center;align-self:flex-start;gap:var(--el-measure-tag-gap)}
.link svg,.tag svg,.asof svg{width:var(--el-measure-icon-small);height:var(--el-measure-icon-small)}
.back{margin:calc(-1*var(--el-space-sm)) 0 calc(-1*var(--el-space-xs))}
.row{display:flex;flex-wrap:wrap;align-items:center;gap:var(--el-measure-tag-gap) var(--el-space-sm)}
.asof{display:inline-flex;align-items:center;gap:var(--el-measure-tag-gap);color:var(--el-color-text-secondary)}
.tag{display:inline-flex;align-items:center;gap:var(--el-measure-tag-gap);min-height:var(--el-size-tag);padding:var(--el-space-xxs) var(--el-space-xs);border-radius:var(--el-radius-tag);font-size:var(--el-font-small-size);line-height:var(--el-font-small-line);font-weight:var(--el-font-bold)}
.btn{width:100%;min-height:var(--el-size-button);padding:var(--el-space-xs) var(--el-space-lg);display:inline-flex;align-items:center;justify-content:center;gap:var(--el-space-xs);border:var(--el-measure-edge) solid var(--el-color-control-border);border-radius:var(--el-radius-control);background:var(--el-color-surface);color:var(--el-color-ink);font:inherit;font-weight:var(--el-font-bold);text-align:center;text-decoration:none;cursor:pointer}
.btn.main{background:var(--el-color-ink);border-color:var(--el-color-ink);color:var(--el-color-on-dark)}
.btn.risky{color:var(--el-tone-failed-text);border-color:var(--el-tone-failed-edge)}
.btn.words{width:auto;align-self:flex-start;justify-content:flex-start;padding:0;border:0;background:none;color:var(--el-color-link);font-weight:var(--el-font-regular);text-decoration:underline;text-align:left}
[aria-busy=true] .btn{opacity:.6}
.pair{display:flex;gap:var(--el-space-sm)}
.box,.item{background:var(--el-color-surface);border:var(--el-measure-edge) solid var(--el-color-divider);border-radius:var(--el-radius-card);padding:var(--el-space-md)}
.item{padding:var(--el-space-sm) var(--el-space-md)}
.note,.bar{display:flex;gap:var(--el-space-sm);padding:var(--el-space-sm) var(--el-space-md)}
.note{border-radius:var(--el-radius-card)}
.note>div,.bar>div{flex:1 1 auto;min-width:0}
.note p,.bar p{color:var(--el-color-text)}
.bar .wide{display:flex;gap:var(--el-space-sm);padding-top:0;padding-bottom:0}
.bar{padding-left:0;padding-right:0;border-width:0 0 var(--el-measure-edge)!important}
dl{display:flex;flex-direction:column;gap:var(--el-space-xs)}
dd{font-weight:var(--el-font-bold)}
dd p{font-weight:inherit}
.big{font-size:var(--el-font-heading-size);line-height:var(--el-font-heading-line);letter-spacing:var(--el-font-code-spacing)}
.steps{display:flex;flex-direction:column;gap:var(--el-space-sm)}
.steps li{display:flex;gap:var(--el-space-sm)}
.steps div>b{font-size:var(--el-font-lead-size);line-height:var(--el-font-lead-line)}
.num{flex:none;width:var(--el-measure-avatar-large);height:var(--el-measure-avatar-large);border-radius:50%;background:var(--el-color-brand);color:var(--el-color-ink);display:flex;align-items:center;justify-content:center;font-size:var(--el-font-title-size);font-weight:var(--el-font-bold)}
.past li{display:flex;gap:var(--el-space-sm)}
.past li>div{padding-bottom:var(--el-space-md)}
.past li:last-child>div{padding-bottom:0}
.rail{flex:none;width:var(--el-measure-icon-notice);display:flex;flex-direction:column;align-items:center}
.rail::before{content:"";width:var(--el-measure-icon-tiny);height:var(--el-measure-icon-tiny);margin-top:var(--el-space-xxs);border-radius:50%;background:var(--el-color-ink)}
.past li:not(:last-child) .rail::after{content:"";flex:1 1 auto;width:var(--el-measure-edge-strong);margin-top:var(--el-space-xxs);background:var(--el-color-control-border)}
.open .rail::before{border:var(--el-measure-edge-strong) dashed var(--el-tone-unknown-edge);background:var(--el-color-surface)}
.mark svg{width:var(--el-measure-icon-page);height:var(--el-measure-icon-page)}
.field{display:flex;flex-direction:column;gap:var(--el-measure-tag-gap);min-width:0}
.field label,legend{font-weight:var(--el-font-bold)}
legend{padding:0;margin-bottom:var(--el-space-xs)}
input[type=text],input[type=file],textarea{width:100%;min-height:var(--el-size-input);padding:var(--el-space-xs) var(--el-space-sm);border:var(--el-measure-edge) solid var(--el-color-control-border);border-radius:var(--el-radius-control);background:var(--el-color-surface);color:var(--el-color-text);font:inherit}
textarea{resize:vertical}
[aria-invalid=true]{border:var(--el-measure-edge-strong) solid var(--el-tone-failed-edge)!important}
.bad{display:flex;gap:var(--el-space-xs);color:var(--el-tone-failed-text)}
.pick{min-height:var(--el-size-button);display:flex;gap:var(--el-space-sm);align-items:flex-start;padding:var(--el-space-sm);border:var(--el-measure-edge) solid var(--el-color-control-border);border-radius:var(--el-radius-control);background:var(--el-color-surface);cursor:pointer}
.pick.plain{min-height:var(--el-size-touch);padding:0;border:0;background:none;align-items:center}
.pick input{flex:none;width:var(--el-size-choice);height:var(--el-size-choice);margin:0;accent-color:var(--el-color-ink)}
.pick span span{display:block}
.option{display:flex;align-items:center;justify-content:space-between;gap:var(--el-space-sm);padding:var(--el-space-sm) var(--el-space-md);border:var(--el-measure-edge) solid var(--el-color-control-border);border-radius:var(--el-radius-control);color:var(--el-color-text);text-decoration:none}
.option b,.option span span{display:block}
.photo{flex:none;width:var(--el-measure-photo);height:var(--el-measure-photo);border:var(--el-measure-edge) solid var(--el-color-control-border);border-radius:var(--el-radius-card);background:var(--el-color-surface-sunk);display:flex;align-items:center;justify-content:center;text-align:center;object-fit:cover}
.who{display:flex;gap:var(--el-space-md);align-items:center}
.who b{display:block;font-size:var(--el-font-title-size);line-height:var(--el-font-title-line)}
.apart{display:flex;flex-wrap:wrap;justify-content:space-between;gap:var(--el-space-xxs) var(--el-space-sm)}
.busy{position:fixed;left:0;right:0;bottom:0;padding:var(--el-space-sm);background:var(--el-color-ink);color:var(--el-color-on-dark);text-align:center}
.busy:empty{display:none}
.bone{height:var(--el-space-md);border-radius:var(--el-radius-tag);background:var(--el-color-divider)}
`;

const tones = Object.entries(tone).map(
  ([name, { text, fill, edge, edgeWidth, edgeStyle }]) =>
    `.${name}{color:${text};background:${fill};border:${edgeWidth}px ${edgeStyle} ${edge}}` +
    `.mark.${name}{color:${name === "neutral" ? color.textSecondary : edge};background:none;border:0}`,
);

const used = new Set(rules.match(/--el-[a-z-]+/g));

/** The page carries its own styles, so only the variables they use come along. */
const variables = cssVariables.replace(/(--el-[a-z-]+):[^;}]*;?/g, (declaration, name: string) =>
  used.has(name) ? declaration : "",
);

export const styles = `${variables}${rules.replaceAll("\n", "")}${tones.join("")}`;
