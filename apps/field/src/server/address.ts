const ON_THIS_COMPUTER = /^http:\/\/localhost(:\d{1,5})?$/;
const SECURE = /^https:\/\/[a-z0-9.-]+(:\d{1,5})?$/i;

/**
 * The server this build talks to, without a slash at the end. Null when the build names none or
 * one it may not use, and then the app says that this build is not set up.
 */
export function serverAddress(
  configured: string | undefined,
  isDevelopment: boolean,
): string | null {
  const address = (configured ?? "").trim().replace(/\/$/, "");
  if (SECURE.test(address)) return address;
  return isDevelopment && ON_THIS_COMPUTER.test(address) ? address : null;
}
