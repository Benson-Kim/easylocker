import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { View } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { type Language, LanguageContext, RoleContext, useText } from "../src/i18n/translate";
import { type Environment, Root } from "../src/app/Root";
import { DrawnScale } from "../src/ui/basics";
import { Shell } from "../src/ui/shell";
import { syncWords } from "../src/ui/syncWords";
import { type State, states, WELL } from "./states";
import { shopShell } from "./shopStates";
import { MARY, ROSE, squareOf } from "./sample/shop";
import { CODE, DIGITS, sampleWorld } from "./sample/world";
import { NOW } from "./sample/work";

/** What to show stands in the address. After the `#` it can change without loading the page again. */
function readAddress() {
  const asked = new URLSearchParams(location.hash.slice(1) || location.search);
  const language: Language = asked.get("lang") === "sw" ? "sw" : "en";
  return { name: asked.get("state"), language, scale: Number(asked.get("text") ?? "1") };
}

const EMPTY = { top: 0, right: 0, bottom: 0, left: 0 };
const AREA = { insets: EMPTY, frame: { x: 0, y: 0, width: innerWidth, height: innerHeight } };
const no = () => undefined;

function OneState(props: { readonly state: State; readonly language: Language }) {
  const words = useText();
  const { show, status = WELL, isOffline = false } = props.state;
  const shell = {
    now: () => NOW,
    initials: "KO",
    sync: syncWords(status, !isOffline, NOW, words),
    newNotices: 2,
    openTab: no,
    leaveTab: () => false,
    openRecords: no,
    openNotices: no,
    openHelp: no,
    callSupport: no,
    hasSupport: true,
    otherLanguage: { name: props.language === "en" ? "Kiswahili" : "English", choose: no },
  };
  const own = props.state.isShop ? shopShell(words.t) : {};
  return <Shell.Provider value={{ ...shell, ...own }}>{show()}</Shell.Provider>;
}

function Walk(props: { readonly isShop: boolean }) {
  const { isShop } = props;
  const [environment, setEnvironment] = useState<Environment | null>(null);
  useEffect(() => {
    void sampleWorld(isShop ? { shop: [MARY, ROSE] } : {}).then(
      ({ environment: made, phone, restarted }) => {
        Object.assign(window, {
          field: {
            phone,
            restart: () => setEnvironment(restarted()),
            DIGITS,
            CODE,
            square: squareOf(),
          },
        });
        setEnvironment(made);
      },
    );
  }, [isShop]);
  return environment && <Root key={environment.openStore.toString()} environment={environment} />;
}

function List() {
  return (
    <div style={{ font: "16px sans-serif", padding: 16, overflow: "auto" }}>
      <h1>Field app preview</h1>
      <p>
        <a href="?state=walk">Walk through the app</a> with sample work, or{" "}
        <a href="?state=walk-shop">as a shop</a>. In the console{" "}
        <code>field.phone.show(&quot;4820552831074&quot;)</code> shows a label to the scanner and{" "}
        <code>field.phone.setOnline(false)</code> takes the network away. Digits {DIGITS}, code{" "}
        {CODE}.
      </p>
      <ul>
        {Object.entries(states).map(([id, { frame }]) => (
          <li key={id}>
            <a href={`?state=${id}`}>{id}</a> <a href={`?state=${id}&lang=sw`}>sw</a>{" "}
            <a href={`?state=${id}&text=2`}>200%</a> <small>{frame}</small>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Preview() {
  const [{ name, language, scale }, setAsked] = useState(readAddress);
  useEffect(() => {
    const read = () => setAsked(readAddress());
    addEventListener("hashchange", read);
    return () => removeEventListener("hashchange", read);
  }, []);
  if (name === null) return <List />;
  const state = states[name];
  return (
    <SafeAreaProvider initialMetrics={AREA}>
      <DrawnScale.Provider value={scale}>
        <LanguageContext.Provider value={language}>
          <View style={{ flex: 1 }}>
            {state ? (
              <RoleContext.Provider value={state.isShop ? "SHOP" : "RIDER"}>
                <OneState key={name} state={state} language={language} />
              </RoleContext.Provider>
            ) : (
              <Walk isShop={name === "walk-shop"} />
            )}
          </View>
        </LanguageContext.Provider>
      </DrawnScale.Provider>
    </SafeAreaProvider>
  );
}

Object.assign(window, { stateNames: Object.keys(states) });

const root = document.getElementById("root");
if (root) createRoot(root).render(<Preview />);
