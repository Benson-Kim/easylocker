"use client";

import { RouteFailed, type RouteFailedProps } from "../features/home/RouteFailed";

export default function RouteError(props: RouteFailedProps) {
  return (
    <main>
      <RouteFailed {...props} />
    </main>
  );
}
