import { type NextRequest, NextResponse } from "next/server";

import { NONCE_HEADER, securityHeaders } from "./lib/security/headers";

export function proxy(request: NextRequest): NextResponse {
  const nonce = btoa(crypto.randomUUID());
  const forwardedProtocol = request.headers.get("x-forwarded-proto");
  const headers = securityHeaders({
    nonce,
    isDevelopment: process.env.NODE_ENV === "development",
    isHttps: (forwardedProtocol ?? request.nextUrl.protocol).startsWith("https"),
    allowSameOriginFraming: isDemoPath(request.nextUrl.pathname),
    isPublicParcelPage: PUBLIC_PARCEL_PAGE.test(request.nextUrl.pathname),
    mayAskPosition: DOOR_PAGE.test(request.nextUrl.pathname),
  });

  const forwarded = new Headers(request.headers);
  forwarded.set(NONCE_HEADER, nonce);
  forwarded.set("Content-Security-Policy", headers["Content-Security-Policy"] ?? "");
  const response = NextResponse.next({ request: { headers: forwarded } });
  for (const [name, value] of Object.entries(headers)) response.headers.set(name, value);
  return response;
}

const PUBLIC_PARCEL_PAGE = /^(?:\/demo)?\/my-parcel(?:\/|$)/;
const DOOR_PAGE = /^(?:\/demo)?\/my-parcel\/address$/;

function isDemoPath(pathname: string): boolean {
  return pathname === "/demo" || pathname.startsWith("/demo/");
}

export const config = { matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"] };
