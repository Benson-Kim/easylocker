"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { createApiClient } from "../../lib/api/client";
import { useClock } from "../../lib/clock/ClockProvider";
import { holdTyped } from "../../lib/kept/typed";
import { useOnline } from "../../lib/useOnline";
import { announceSessionChange } from "../session/sessionChannel";
import { signInAdapter } from "../sign-in/adapter";
import { SignIn } from "../sign-in/SignIn";
import { openDeviceDrafts } from "./deviceStore";
import { deviceLastMethod } from "./lastMethod";

/** `next` has already been checked to be a page of this site. */
export function SignInPage({ next }: { next: string }) {
  const clock = useClock();
  const router = useRouter();
  const online = useOnline();
  const [port] = useState(() =>
    signInAdapter(createApiClient({ clock, fetch: (...request) => fetch(...request) })),
  );
  const [isTextKept, setIsTextKept] = useState(false);
  useEffect(() => openDeviceDrafts(clock).tidy(), [clock]);
  useEffect(() => setIsTextKept(holdTyped(clock())), [clock]);
  return (
    <SignIn
      port={port}
      online={online}
      lastMethod={deviceLastMethod}
      isTextKept={isTextKept}
      onSignedIn={() => {
        announceSessionChange();
        router.replace(next);
      }}
    />
  );
}
