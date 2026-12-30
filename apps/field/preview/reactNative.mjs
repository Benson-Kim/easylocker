export * from "react-native-web";

/** There are no native modules in a browser. */
export const TurboModuleRegistry = { get: () => null, getEnforcing: () => null };

const listeners = [];

/** The Escape key stands in for the phone's back button. */
export const BackHandler = {
  exitApp: () => undefined,
  addEventListener: (_, listener) => {
    listeners.push(listener);
    return { remove: () => void listeners.splice(listeners.indexOf(listener), 1) };
  },
  press: () => [...listeners].reverse().some((listener) => listener()),
};
globalThis.addEventListener?.("keydown", ({ key }) => key === "Escape" && BackHandler.press());
