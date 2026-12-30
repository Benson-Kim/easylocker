"use client";

import type { Dispatch, SetStateAction } from "react";

import { DocumentUpload } from "../../components/DocumentUpload";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { photoOf } from "./model";
import type { Photo } from "./port";

export interface PhotoPickerProps {
  photos: readonly Photo[];
  isDisabled: boolean;
  /** A photo takes a moment to get ready, so a change starts from whatever is there by then. */
  onChange: Dispatch<SetStateAction<readonly Photo[]>>;
}

export function PhotoPicker({ photos, isDisabled, onChange }: PhotoPickerProps) {
  const { t } = useLanguage();
  return (
    <>
      {photos.map((photo, index) => (
        <DocumentUpload
          key={`${index}-${photo.name}`}
          label={t("cases.photo", { number: index + 1 })}
          hint=""
          fileName={photo.name}
          preview={photo.preview}
          isDisabled={isDisabled}
          onFile={(next) =>
            onChange((before) => before.map((one, at) => (at === index ? photoOf(next) : one)))
          }
          onRemove={() => onChange((before) => before.filter((_, at) => at !== index))}
        />
      ))}
      <DocumentUpload
        label={t("cases.photos")}
        hint={t("cases.photos.hint")}
        fileName={null}
        isDisabled={isDisabled}
        onFile={(photo) => onChange((before) => [...before, photoOf(photo)])}
      />
    </>
  );
}
