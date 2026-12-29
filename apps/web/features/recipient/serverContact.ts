import type { Recipient } from "@easylocker/contracts";

import type { ProxySettings } from "../../lib/bff/settings";
import { formatPhone } from "../../lib/format/phone";
import { type Contact, noContact } from "./contact";

type Answer = Recipient.ShowContactRecipientContactGet.ResponseBody;

const KEPT_MS = 60_000;
/** A page does not wait long for the line below it. */
const LONGEST_WAIT_MS = 1_500;

const clock = (hour: number) => `${String(hour).padStart(2, "0")}:00`;

export function contactFrom(answer: Answer): Contact {
  const { support_phone: phone, opens_hour, closes_hour, sender_names } = answer;
  return {
    call: phone
      ? {
          phone: formatPhone(phone),
          dial: phone.replace(/[^\d+]/g, ""),
          opens: clock(opens_hour),
          closes: clock(closes_hour),
        }
      : null,
    menu: null,
    senders: sender_names,
  };
}

/** Asks once a minute. While the server does not answer, what it said before still holds. */
export function contacts(tools: { fetch: typeof fetch; settings: () => ProxySettings }) {
  let known = noContact;
  let askedAt = Number.NEGATIVE_INFINITY;
  let asking: Promise<void> | null = null;

  async function ask(): Promise<void> {
    try {
      const target = new URL(tools.settings().apiBaseUrl);
      target.pathname = `${target.pathname.replace(/\/$/, "")}/recipient/contact`;
      const signal = AbortSignal.timeout(LONGEST_WAIT_MS);
      const response = await tools.fetch(target, { cache: "no-store", redirect: "manual", signal });
      if (response.ok) known = contactFrom((await response.json()) as Answer);
    } catch {
      // The page is worth more than the line below it.
    }
  }

  return async (now: number): Promise<Contact> => {
    if (now - askedAt >= KEPT_MS || now < askedAt) {
      askedAt = now;
      asking = ask();
    }
    // What is known is shown at once, and the answer is for the next page.
    if (known === noContact) await asking;
    return known;
  };
}
