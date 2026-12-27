import type { Environment } from "../app/environment";
import { WhatPage } from "../app/flows/CommonPages";
import { Frame, type FrameProps } from "../app/Frame";
import type { Route } from "../navigation/stack";
import type { RiderTab } from "../ui/field";
import type { ShellState } from "../ui/shell";
import { BatteryPage, Page } from "./flows/Pages";
import type { RiderDesk } from "./riderDesk";

const HOME: Route = { name: "today" };
const BUSY: ReadonlySet<Route["name"]> = new Set([
  "deliver",
  "collect",
  "couldNot",
  "handIn",
  "takeFrom",
  "loadTrip",
]);
const ROUTES: FrameProps<RiderDesk, Route>["routes"] = {
  records: { name: "records" },
  notices: { name: "notices" },
  help: { name: "help", kind: null },
  tab: (tab) => ({ name: tab as RiderTab }),
};

type Given = "records" | "firstRead" | "preferences" | "changePreferences" | "signOut";

export function RiderWork(
  props: Pick<FrameProps<RiderDesk, Route>, Given> & {
    readonly desk: RiderDesk;
    readonly environment: Environment;
    readonly shell: ShellState;
  },
) {
  const { desk } = props;
  return (
    <Frame
      {...props}
      shell={{ ...props.shell, initials: initialsOf(desk.rider.name) }}
      home={HOME}
      routes={ROUTES}
      isBusy={({ name }) => BUSY.has(name)}
      first={(): Route | null => {
        const [toGive] = desk.getView().toGive;
        return toGive === undefined ? null : { name: "deliver", parcelId: toGive.custody.parcelId };
      }}
      pages={{
        privacy: (onRead) => <WhatPage isFirstTime onRead={onRead} />,
        battery: (percent, onWritten) => <BatteryPage percent={percent} onWritten={onWritten} />,
        route: (route) => <Page route={route} />,
      }}
    />
  );
}

export const initialsOf = (name: string) =>
  name
    .split(" ")
    .map((part) => part.charAt(0))
    .slice(0, 2)
    .join("");
