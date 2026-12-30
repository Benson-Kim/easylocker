import type { Metadata } from "next";
import { cookies } from "next/headers";

import { LANGUAGE_COOKIE, languageFrom } from "./languagePreference";
import { type MessageKey, translatorFor } from "./translate";

/** The browser tab's title, in the person's language. */
export async function pageTitle(page: MessageKey): Promise<Metadata> {
  const { t } = translatorFor(languageFrom((await cookies()).get(LANGUAGE_COOKIE)?.value));
  return { title: `${t(page)} · ${t("app.name")}` };
}
