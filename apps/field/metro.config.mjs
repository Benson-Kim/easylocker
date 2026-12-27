import { getDefaultConfig } from "expo/metro-config";

import { notInTheApp } from "./notInTheApp.mjs";

const config = getDefaultConfig(import.meta.dirname);

export default {
  ...config,
  resolver: {
    ...config.resolver,
    blockList: [config.resolver.blockList, notInTheApp].flat().filter(Boolean),
  },
};
