"use client";

import { useState } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { measure } from "../../theme/tokens";
import { type DemoSelection, parseSelection, previewHref } from "./selection";

export const FRAME_WIDTHS = {
  phone: measure.phoneWidth,
  tablet: measure.tabletWidth,
  wide: measure.desktopWidth,
} as const;
export type FrameWidth = keyof typeof FRAME_WIDTHS;

export function useDemoGallery() {
  const { language, setLanguage } = useLanguage();
  const [selection, setSelection] = useState<DemoSelection>(() => parseSelection({}));
  const [width, setWidth] = useState<FrameWidth>("phone");
  return {
    selection,
    width,
    language,
    setLanguage,
    setWidth,
    setScenario: (scenario: DemoSelection["scenario"]) =>
      setSelection((current) => ({ ...current, scenario })),
    setPerson: (person: DemoSelection["person"]) =>
      setSelection((current) => ({ ...current, person, organisation: null })),
    setOrganisation: (organisation: string) =>
      setSelection((current) => ({ ...current, organisation })),
    src: previewHref(selection),
  };
}
