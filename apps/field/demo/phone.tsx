import { useEffect } from "react";

import type { Phone, ScannerProps } from "../src/phone/ports";

/** The phone as it is, and a way to hold a sample label in front of the open scanner. */
export function demoPhone(real: Phone) {
  let onCode: ((text: string) => void) | null = null;
  const { Scanner: Camera } = real;
  function Scanner(props: ScannerProps) {
    const { onCode: seen } = props;
    useEffect(() => {
      onCode = seen;
      return () => {
        if (onCode === seen) onCode = null;
      };
    }, [seen]);
    return <Camera {...props} />;
  }
  const phone: Phone = { ...real, Scanner };
  return { phone, show: (label: string) => onCode?.(label) };
}
