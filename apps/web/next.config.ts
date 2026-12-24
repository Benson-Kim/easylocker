import type { NextConfig } from "next";

import { staticSecurityHeaders } from "./lib/security/headers";

const isProduction = process.env.NODE_ENV === "production";

/** Pages get theirs from proxy.ts. The development server sends one script as JSON. */
const staticFiles = {
  source: "/_next/static/:path*",
  headers: Object.entries(staticSecurityHeaders).map(([key, value]) => ({ key, value })),
};

const config: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  devIndicators: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
  transpilePackages: ["@easylocker/contracts", "@easylocker/rules"],
  headers: () => Promise.resolve(isProduction ? [staticFiles] : []),
};

export default config;
