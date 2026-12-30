export const NONCE_HEADER = "x-nonce";

export interface PolicyOptions {
  nonce: string;
  isDevelopment: boolean;
  isHttps: boolean;
  /** Only the demo gallery frames one of our own pages. */
  allowSameOriginFraming: boolean;
}

/**
 * `style-src-attr` stays open because Ant and React render `style` attributes on the server and
 * an attribute cannot carry a nonce. Style elements and every script need one.
 */
export function contentSecurityPolicy(options: PolicyOptions): string {
  const { nonce, isDevelopment, isHttps, allowSameOriginFraming } = options;
  const directives = [
    "default-src 'none'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDevelopment ? " 'unsafe-eval'" : ""}`,
    `style-src-elem 'self' ${isDevelopment ? "'unsafe-inline'" : `'nonce-${nonce}'`}`,
    "style-src-attr 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    `connect-src 'self'${isDevelopment ? " ws: wss:" : ""}`,
    "manifest-src 'self'",
    "worker-src 'self'",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'self'",
    `frame-src ${allowSameOriginFraming ? "'self'" : "'none'"}`,
    `frame-ancestors ${allowSameOriginFraming ? "'self'" : "'none'"}`,
  ];
  if (isHttps) directives.push("upgrade-insecure-requests");
  return directives.join("; ");
}

export function securityHeaders(options: PolicyOptions): Record<string, string> {
  return {
    "Content-Security-Policy": contentSecurityPolicy(options),
    "X-Frame-Options": options.allowSameOriginFraming ? "SAMEORIGIN" : "DENY",
    ...staticSecurityHeaders,
    ...(options.isHttps
      ? { "Strict-Transport-Security": "max-age=63072000; includeSubDomains" }
      : {}),
  };
}

export const staticSecurityHeaders = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "same-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
  "Cross-Origin-Opener-Policy": "same-origin",
  "Cross-Origin-Resource-Policy": "same-origin",
} as const;
