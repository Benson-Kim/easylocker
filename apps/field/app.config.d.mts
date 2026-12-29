interface Config {
  readonly name: string;
  readonly android: { readonly package: string; readonly blockedPermissions?: readonly string[] };
}
export default function configure(given: { readonly config: Config }): Config;
