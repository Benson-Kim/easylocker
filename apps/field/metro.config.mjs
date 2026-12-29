import { getDefaultConfig } from "expo/metro-config";

import { notInTheApp, notInTheDemo } from "./notInTheApp.mjs";
import { isDemo } from "./variant.mjs";

const config = getDefaultConfig(import.meta.dirname);
const closed = isDemo ? notInTheDemo : notInTheApp;

export default {
  ...config,
  /** What one variant has read must never be handed to the other. */
  cacheVersion: `${config.cacheVersion ?? ""}${isDemo ? "demo" : "app"}`,
  resolver: {
    ...config.resolver,
    blockList: [config.resolver.blockList, closed].flat().filter(Boolean),
  },
};
