"use client";

import Link from "next/link";
import { type ComponentProps, createContext, type ReactNode, useContext } from "react";

export type ResolveHref = (path: string) => string;

const ResolveHrefContext = createContext<ResolveHref>((path) => path);

/** Lets a host page such as the demo keep in-app links inside itself. */
export function HrefProvider({ resolve, children }: { resolve: ResolveHref; children: ReactNode }) {
  return <ResolveHrefContext value={resolve}>{children}</ResolveHrefContext>;
}

export function useResolveHref(): ResolveHref {
  return useContext(ResolveHrefContext);
}

export function RouteLink({
  href,
  ...props
}: Omit<ComponentProps<typeof Link>, "href"> & { href: string }) {
  return <Link {...props} href={useResolveHref()(href)} prefetch={false} />;
}
