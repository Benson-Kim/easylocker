import { useEffect } from "react";
import { BackHandler } from "react-native";

/**
 * The phone's own back button does what the arrow does. Where a page has no arrow, its buttons
 * are the only way on, and the press is taken so that nothing half done is left behind.
 */
export function useHardwareBack(onBack: (() => boolean) | null): void {
  useEffect(() => {
    const listener = BackHandler.addEventListener("hardwareBackPress", () => onBack?.() ?? true);
    return () => listener.remove();
  }, [onBack]);
}
