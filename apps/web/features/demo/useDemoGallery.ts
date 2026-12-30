"use client";

import { useState } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { measure } from "../../theme/tokens";
import { type DemoScreenId, screenState } from "./screens";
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
    setScreen: (id: DemoScreenId | null) =>
      setSelection((current) => ({
        ...current,
        person: parseSelection(id ? { screen: id } : {}).person,
        organisation: null,
        screen: id && { id, state: screenState(id, null) },
      })),
    setScreenState: (state: string) =>
      setSelection((current) => ({
        ...current,
        screen: current.screen && { ...current.screen, state },
      })),
    setScenario: (scenario: DemoSelection["scenario"]) =>
      setSelection((current) => ({ ...current, scenario })),
    setPerson: (person: DemoSelection["person"]) =>
      setSelection((current) => ({ ...current, person, organisation: null })),
    setOrganisation: (organisation: string) =>
      setSelection((current) => ({ ...current, organisation })),
    src: previewHref(selection),
  };
}
