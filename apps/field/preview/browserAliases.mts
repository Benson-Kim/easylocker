import { join } from "node:path";

/** Android screens in a browser or a test: React Native's web twin, and one copy of React. */
export function fieldInBrowser(app: string) {
  const own = (name: string) => join(app, "node_modules", name);
  return {
    alias: [
      { find: /^react-native$/, replacement: "react-native-web" },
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
