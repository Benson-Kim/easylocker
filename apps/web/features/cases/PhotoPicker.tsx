"use client";

import { DeleteOutlined, PaperClipOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { DocumentUpload } from "../../components/DocumentUpload";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Cases.module.css";
import { photoOf } from "./model";
import type { Photo } from "./port";

export interface PhotoPickerProps {
  photos: readonly Photo[];
  isDisabled: boolean;
  onChange: (photos: readonly Photo[]) => void;
}

export function PhotoPicker({ photos, isDisabled, onChange }: PhotoPickerProps) {
  const { t } = useLanguage();
  return (
    <>
      {photos.length > 0 ? (
        <ul className={styles.photos}>
          {photos.map((photo, index) => (
            <li key={`${index}-${photo.name}`} className={styles.photo}>
              <span className={styles.file}>
                <PaperClipOutlined aria-hidden />
                <span>{photo.name}</span>
              </span>
              <Button
                disabled={isDisabled}
                icon={<DeleteOutlined aria-hidden />}
                aria-label={t("cases.photo.remove", { name: photo.name })}
                onClick={() => onChange(photos.filter((_, at) => at !== index))}
              />
            </li>
          ))}
        </ul>
      ) : null}
      <DocumentUpload
        label={t("cases.photos")}
        hint={t("cases.photos.hint")}
        fileName={null}
        isDisabled={isDisabled}
        onFile={(file) => onChange([...photos, photoOf(file)])}
      />
    </>
  );
}
