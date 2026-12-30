"use client";

import { Button, type ButtonProps } from "antd";
import { useRouter } from "next/navigation";
import type { MouseEvent } from "react";

import { useResolveHref } from "./RouteLink";

/** A link that looks like a button and still moves without a full page load. */
export function ButtonLink({ href, ...props }: Omit<ButtonProps, "onClick"> & { href: string }) {
  const router = useRouter();
  const target = useResolveHref()(href);
  const follow = (event: MouseEvent<HTMLElement>) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    router.push(target);
  };
  return <Button {...props} href={target} onClick={follow} />;
}
