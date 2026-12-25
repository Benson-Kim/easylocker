import { NextRequest } from "next/server";
import { describe, expect, test } from "vitest";

import { proxy } from "../../proxy";
import { contentSecurityPolicy, NONCE_HEADER } from "./headers";

const production = {
  nonce: "abc",
  isDevelopment: false,
  isHttps: true,
  allowSameOriginFraming: false,
};

function directives(policy: string): Record<string, string> {
  return Object.fromEntries(
    policy.split("; ").map((directive) => {
      const [name = "", ...values] = directive.split(" ");
      return [name, values.join(" ")];
    }),
  );
}

describe("content security policy", () => {
  const policy = directives(contentSecurityPolicy(production));

  test("runs only scripts and style elements that carry the nonce", () => {
    expect(policy["script-src"]).toBe("'self' 'nonce-abc' 'strict-dynamic'");
    expect(policy["style-src-elem"]).toBe("'self' 'nonce-abc'");
  });

  test("closes everything it does not name", () => {
    expect(policy).toMatchObject({
      "default-src": "'none'",
      "object-src": "'none'",
      "base-uri": "'none'",
      "form-action": "'self'",
      "connect-src": "'self'",
      "frame-src": "'none'",
      "frame-ancestors": "'none'",
    });
    expect(policy).toHaveProperty("upgrade-insecure-requests");
  });

  test("relaxes scripts only in development", () => {
    const development = contentSecurityPolicy({ ...production, isDevelopment: true });
    expect(contentSecurityPolicy(production)).not.toContain("unsafe-eval");
    expect(development).toContain("unsafe-eval");
    expect(directives(development)["script-src"]).not.toContain("unsafe-inline");
  });
});

describe("proxy", () => {
  const respond = (url: string, headers: Record<string, string> = {}) =>
    proxy(new NextRequest(url, { headers })).headers;
  const nonceOf = (headers: Headers) =>
    /'nonce-([^']+)'/.exec(headers.get("Content-Security-Policy") ?? "")?.[1];

  test("sends the security headers on every page", () => {
    const headers = respond("http://localhost/parcels");
    expect(headers.get("X-Frame-Options")).toBe("DENY");
    expect(headers.get("X-Content-Type-Options")).toBe("nosniff");
    expect(headers.get("Referrer-Policy")).toBe("same-origin");
    expect(headers.get("Strict-Transport-Security")).toBeNull();
    expect(respond("https://localhost/").get("Strict-Transport-Security")).toContain("max-age");
  });

  test("makes a new nonce each time and ignores one sent by the browser", () => {
    const first = nonceOf(respond("http://localhost/", { [NONCE_HEADER]: "chosen" }));
    const second = nonceOf(respond("http://localhost/"));
    expect(first).toBeTruthy();
    expect(first).not.toBe("chosen");
    expect(first).not.toBe(second);
  });

  test("only the demo may be framed, and only by us", () => {
    expect(respond("http://localhost/demo/preview").get("X-Frame-Options")).toBe("SAMEORIGIN");
    expect(respond("http://localhost/demonstration").get("X-Frame-Options")).toBe("DENY");
  });

  test("pages for people with no account send no referrer, and one of them may ask for a position", () => {
    const position = (url: string) => respond(url).get("Permissions-Policy");
    for (const path of ["my-parcel", "my-parcel/code", "demo/my-parcel/address"]) {
      expect(respond(`http://localhost/${path}`).get("Referrer-Policy")).toBe("no-referrer");
    }
    expect(respond("http://localhost/my-parcels").get("Referrer-Policy")).toBe("same-origin");
    expect(position("http://localhost/my-parcel/address")).toContain("geolocation=(self)");
    expect(position("http://localhost/my-parcel/code")).toContain("geolocation=()");
    expect(position("http://localhost/home")).toContain("geolocation=()");
  });
});
