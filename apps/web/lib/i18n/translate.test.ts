import { describe, expect, test } from "vitest";

import { callsEn } from "./calls.en";
import { callsSw } from "./calls.sw";
import { demoEn } from "./demo.en";
import { demoSw } from "./demo.sw";
import { demoStaffEn } from "./demoStaff.en";
import { demoStaffSw } from "./demoStaff.sw";
import { en as ownEn, type MessageKey } from "./en";
import { languageCookie, languageFrom } from "./languagePreference";
import { sw as ownSw, swahiliReviewState } from "./sw";
import { correctionsEn } from "./corrections.en";
import { correctionsSw } from "./corrections.sw";
import { deviceWordsEn } from "./deviceWords.en";
import { deviceWordsSw } from "./deviceWords.sw";
import { handOnEn } from "./handOn.en";
import { handOnSw } from "./handOn.sw";
import { holdersEn } from "./holders.en";
import { holdersSw } from "./holders.sw";
import { invitedEn } from "./invited.en";
import { invitedSw } from "./invited.sw";
import { objectionEn } from "./objection.en";
import { objectionSw } from "./objection.sw";
import { ourWordEn } from "./ourWord.en";
import { ourWordSw } from "./ourWord.sw";
import { peopleEn } from "./people.en";
import { peopleSw } from "./people.sw";
import { placeWordsEn } from "./placeWords.en";
import { placeWordsSw } from "./placeWords.sw";
import { settingNamesEn } from "./settingNames.en";
import { settingNamesSw } from "./settingNames.sw";
import { staffEn } from "./staff.en";
import { staffSw } from "./staff.sw";
import { createTranslator, fill } from "./translate";
import { withMeEn } from "./withMe.en";
import { withMeSw } from "./withMe.sw";

const en = {
  ...ownEn,
  ...staffEn,
  ...callsEn,
  ...settingNamesEn,
  ...peopleEn,
  ...placeWordsEn,
  ...holdersEn,
  ...handOnEn,
  ...ourWordEn,
  ...withMeEn,
  ...deviceWordsEn,
  ...objectionEn,
  ...correctionsEn,
  ...invitedEn,
  ...demoEn,
  ...demoStaffEn,
};
const sw = {
  ...ownSw,
  ...staffSw,
  ...callsSw,
  ...settingNamesSw,
  ...peopleSw,
  ...placeWordsSw,
  ...holdersSw,
  ...handOnSw,
  ...ourWordSw,
  ...withMeSw,
  ...deviceWordsSw,
  ...objectionSw,
  ...correctionsSw,
  ...invitedSw,
  ...demoSw,
  ...demoStaffSw,
};
const keys = Object.keys(en) as MessageKey[];
const placeholders = (text: string) => [...text.matchAll(/\{\w+\}/g)].map(String).sort();

describe("catalogues", () => {
  test("hold no text of the demo, which every seller would download", () => {
    for (const catalogue of [ownEn, ownSw]) {
      expect(Object.keys(catalogue).filter((key) => key.startsWith("demo."))).toEqual([]);
    }
  });

  test("both languages have the same keys", () => {
    expect(Object.keys(sw).sort()).toEqual([...keys].sort());
  });

  test("no message is empty and both languages use the same placeholders", () => {
    for (const key of keys) {
      expect(sw[key].trim(), key).not.toBe("");
      expect(placeholders(sw[key]), key).toEqual(placeholders(en[key]));
    }
  });

  test("every plural message has both forms", () => {
    const base = (suffix: string) =>
      keys.filter((key) => key.endsWith(suffix)).map((key) => key.slice(0, -suffix.length));
    expect(base(".one").sort()).toEqual(
      base(".other")
        .filter((name) => name !== "sync.refused.fix")
        .sort(),
    );
  });

  test("Swahili says whether a designer drafted it", () => {
    expect(swahiliReviewState("nav.parcels")).toBe("awaiting-review");
    expect(swahiliReviewState("payment.unknown.body")).toBe("awaiting-review-no-designer-draft");
  });
});

describe("translator", () => {
  test("picks the plural form and fills the count", () => {
    const { plural } = createTranslator("en");
    expect(plural("sync.sending.title", 1)).toBe("Sending 1 booking");
    expect(plural("sync.sending.title", 2)).toBe("Sending 2 bookings");
    expect(createTranslator("sw").plural("sync.sending.title", 1)).toBe("Tunatuma kifurushi 1");
  });

  test("fills only its own placeholders", () => {
    expect(fill("{a} {b}", { a: "{b}", b: "x" })).toBe("{b} x");
    expect(fill("{missing} {toString}", {})).toBe("{missing} {toString}");
  });
});

describe("language preference", () => {
  test("falls back to English for anything unexpected", () => {
    expect(languageFrom("sw")).toBe("sw");
    expect(languageFrom("fr")).toBe("en");
    expect(languageFrom(undefined)).toBe("en");
  });

  test("the cookie stays on this site and is secure over HTTPS", () => {
    expect(languageCookie("sw", true)).toMatch(/^language=sw; Path=\/; .*SameSite=Lax; Secure$/);
    expect(languageCookie("sw", false)).not.toContain("Secure");
  });
});
