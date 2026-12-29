import { join } from "node:path";

/** Android screens in a browser or a test: React Native's web twin, and one copy of React. */
export function fieldInBrowser(app: string) {
  const own = (name: string) => join(app, "node_modules", name);
  const shared = (name: string) => join(app, "../../node_modules", name);
  return {
    alias: [
      { find: /^react-native$/, replacement: join(app, "preview/reactNative.mjs") },
      { find: /^react-native-web$/, replacement: shared("react-native-web/dist/index.js") },
      {
        find: /^react-native-svg$/,
        replacement: shared("react-native-svg/lib/module/ReactNativeSVG.web.js"),
      },
      {
        find: /^react-native-safe-area-context$/,
        replacement: shared("react-native-safe-area-context/lib/module/index.js"),
      },
      {
        find: /^@react-native\/assets-registry\/registry$/,
        replacement: shared("react-native-web/dist/modules/AssetRegistry/index.js"),
      },
      { find: /^react$/, replacement: own("react/index.js") },
      { find: /^react\/jsx-runtime$/, replacement: own("react/jsx-runtime.js") },
      { find: /^react\/jsx-dev-runtime$/, replacement: own("react/jsx-dev-runtime.js") },
      { find: /^react-dom$/, replacement: own("react-dom/index.js") },
      { find: /^react-dom\/client$/, replacement: own("react-dom/client.js") },
      { find: /^react-dom\/test-utils$/, replacement: own("react-dom/test-utils.js") },
    ],
    extensions: [".web.tsx", ".web.ts", ".web.js", ".tsx", ".ts", ".mjs", ".js", ".json"],
  };
}
