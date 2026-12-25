"use client";

import {
  CameraOutlined,
  DeleteOutlined,
  PaperClipOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { type ReactNode, useId, useRef, useState } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import { type PreparedPhoto, preparePhoto } from "../lib/preparePhoto";
import styles from "./DocumentUpload.module.css";

export interface DocumentUploadProps {
  label: string;
  hint: string;
  /** What was chosen on this device, or what the server holds. */
  fileName: string | null;
  /** The picture itself, once it is on this device. */
  preview?: string | null;
  /** What to look for in it before it is sent. */
  check?: string;
  /** How the review stands, once there is one. */
  status?: ReactNode;
  /** Why it has to be sent again, or could not be sent. */
  problem?: string | null;
  acceptsPdf?: boolean;
  isDisabled?: boolean;
  onFile: (photo: PreparedPhoto) => void;
  onRemove?: () => void;
}

/** One photo or file. The camera has its own button, because a file dialog hides it. */
export function DocumentUpload(props: DocumentUploadProps) {
  const { label, hint, fileName, status, problem, acceptsPdf = false, onFile } = props;
  const { preview = null, check, isDisabled = false, onRemove } = props;
  const { t } = useLanguage();
  const camera = useRef<HTMLInputElement>(null);
  const files = useRef<HTMLInputElement>(null);
  const id = useId();
  const [isPreparing, setIsPreparing] = useState(false);
  const isBusy = isDisabled || isPreparing;
  const take = async (file: File) => {
    setIsPreparing(true);
    const photo = await preparePhoto(file);
    setIsPreparing(false);
    onFile(photo);
  };
  const input = (kind: "camera" | "files") => (
    <input
      ref={kind === "camera" ? camera : files}
      type="file"
      hidden
      aria-label={`${label}: ${t(`document.${kind}`)}`}
      accept={acceptsPdf && kind === "files" ? "image/*,application/pdf" : "image/*"}
      {...(kind === "camera" ? { capture: "environment" as const } : {})}
      onChange={(event) => {
        const [file] = event.target.files ?? [];
        event.target.value = "";
        if (file) void take(file);
      }}
    />
  );
  const cameraWords = fileName ? "document.again" : "document.camera";
  const filesWords = fileName ? "document.otherFile" : "document.files";
  return (
    <div
      role="group"
      aria-labelledby={id}
      className={`${styles.document} ${problem ? styles.wrong : fileName ? "" : styles.empty}`}
    >
      <p id={id} className={styles.label}>
        {label}
      </p>
      {fileName ? (
        <p className={styles.file}>
          <PaperClipOutlined aria-hidden />
          <span>{fileName}</span>
        </p>
      ) : (
        <p className={styles.hint}>{hint}</p>
      )}
      {preview ? (
        <>
          {/* A picture of a few kilobytes that is already here, so nothing is fetched or resized. */}
          <img src={preview} alt={t("document.preview", { label })} className={styles.preview} />
          {check ? <p className={styles.hint}>{check}</p> : null}
        </>
      ) : null}
      <p role="status">{isPreparing ? t("document.preparing") : null}</p>
      {status ? <div>{status}</div> : null}
      {problem ? (
        <p role="alert" className={styles.problem}>
          {problem}
        </p>
      ) : null}
      {input("camera")}
      {input("files")}
      <div className={styles.actions}>
        <Button
          disabled={isBusy}
          icon={<CameraOutlined aria-hidden />}
          aria-label={`${label}: ${t(cameraWords)}`}
          onClick={() => camera.current?.click()}
        >
          {t(cameraWords)}
        </Button>
        <Button
          disabled={isBusy}
          icon={<UploadOutlined aria-hidden />}
          aria-label={`${label}: ${t(filesWords)}`}
          onClick={() => files.current?.click()}
        >
          {t(filesWords)}
        </Button>
        {onRemove ? (
          <Button
            disabled={isBusy}
            icon={<DeleteOutlined aria-hidden />}
            aria-label={t("cases.photo.remove", { name: fileName ?? label })}
            onClick={onRemove}
          />
        ) : null}
      </div>
    </div>
  );
}
