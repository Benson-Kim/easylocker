import { parseTrackingNumber } from "@easylocker/rules";
import { type ReactNode, useEffect, useRef, useState } from "react";

import { useText } from "../../i18n/translate";
import { type CameraState, ScanLabel, TypeNumber } from "../../screens/scan";
import { Notice } from "../../ui/basics";
import { useWork, useFeel } from "../useWork";

/** The same label stays in view for a while. It counts once until it has been away this long. */
const SAME_LABEL_MS = 2_500;
const DARK_AFTER_MS = 10_000;
const CLEAR_MS = 3_000;

export interface ScanProps {
  readonly title: string;
  readonly step?: string | null;
  readonly prompt?: string;
  readonly children?: ReactNode;
  readonly footer?: ReactNode;
  readonly onNumber: (trackingNumber: string) => void;
  /** Something that is no label, such as the square on another phone. True when it was that. */
  readonly onText?: (text: string) => boolean;
  readonly onBack: () => void;
}

/** One way to read a label, by camera or by hand, for every step that needs one. */
export function Scan(props: ScanProps) {
  const { phone } = useWork();
  const { t } = useText();
  const feel = useFeel();
  const [isTyping, setTyping] = useState(false);
  const [isLit, setLit] = useState(false);
  const [camera, setCamera] = useState<CameraState | null>(null);
  const [isOther, setOther] = useState(false);
  const last = useRef<{ text: string; at: number } | null>(null);
  const isDone = useRef(false);

  useEffect(() => {
    let isHere = true;
    const look = async () => {
      const permission = await phone.camera.permission();
      if (!isHere) return;
      setCamera((now) =>
        permission === "ALLOWED" ? (now === "DARK" ? "DARK" : "LOOKING") : permission,
      );
    };
    void look();
    const stop = phone.onFront(() => void look());
    return () => {
      isHere = false;
      stop();
    };
  }, [phone]);

  useEffect(() => {
    if (camera !== "LOOKING" || isTyping) return;
    const handle = setTimeout(() => setCamera("DARK"), DARK_AFTER_MS);
    return () => clearTimeout(handle);
  }, [camera, isTyping]);

  const found = (text: string) => {
    if (isDone.current) return;
    const at = phone.elapsedMs();
    const isSame = last.current?.text === text && at - last.current.at < SAME_LABEL_MS;
    last.current = { text, at };
    if (isSame) return;
    const number = parseTrackingNumber(text);
    if (number === null && props.onText?.(text)) {
      isDone.current = true;
      return;
    }
    if (number === null) {
      feel("WRONG");
      setOther(true);
      setTimeout(() => setOther(false), CLEAR_MS);
      return;
    }
    isDone.current = true;
    props.onNumber(number);
  };

  if (isTyping) {
    return (
      <TypeNumber
        onFound={props.onNumber}
        onScan={() => setTyping(false)}
        onBack={() => setTyping(false)}
      />
    );
  }
  const { Scanner } = phone;
  const isLive = camera === "LOOKING" || camera === "DARK";
  return (
    <ScanLabel
      title={props.title}
      step={props.step ?? null}
      camera={camera ?? "LOOKING"}
      view={isLive && <Scanner isLit={isLit} onCode={found} onBroken={() => setCamera("BROKEN")} />}
      isLit={isLit}
      {...(props.prompt === undefined ? {} : { prompt: props.prompt })}
      footer={props.footer}
      onLight={() => setLit(!isLit)}
      onType={() => setTyping(true)}
      onAllow={async () => {
        if (camera !== "ASK") return phone.open.appSettings();
        const answer = await phone.camera.ask();
        setCamera(answer === "ALLOWED" ? "LOOKING" : answer);
      }}
      onBack={props.onBack}
    >
      {isOther ? (
        <Notice tone="attention" icon="attention" title={t("scan.notALabel")} isAnnounced>
          {t("scan.notALabel.line")}
        </Notice>
      ) : (
        props.children
      )}
    </ScanLabel>
  );
}
