const HERE = "https://here.invalid";
export const HOME_PATH = "/parcels";
export const SIGN_IN_PATH = "/sign-in";

/**
 * Where to go after signing in. The value comes from the address bar, so anything that is not a
 * page of ours falls back to the start.
 */
export function returnPath(value: unknown): string {
  if (typeof value !== "string" || !/^\/[^/\\]/.test(value) || !URL.canParse(value, HERE)) {
    return HOME_PATH;
  }
  const { origin, pathname, search } = new URL(value, HERE);
  const isPage = origin === HERE && !/^\/(?:api|sign-in)(?:\/|$)/.test(pathname);
  return isPage && !pathname.startsWith("//") ? `${pathname}${search}` : HOME_PATH;
}

export function signInHref(from: string): string {
  const back = returnPath(from);
  return back === HOME_PATH
    ? SIGN_IN_PATH
    : `${SIGN_IN_PATH}?${new URLSearchParams({ next: back })}`;
}
