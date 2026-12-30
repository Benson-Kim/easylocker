import type { Shown } from "../../recipient/page";
import type { PageId, View } from "../../recipient/view";
import { recipientStates } from "./states";

const LINES = [80, 60, 70];

/** A finished page never looks like this. It shows what a page that is sent in parts would. */
export function loadingPage(page: PageId, { words }: View): Shown {
  const bones = LINES.map((width) => (
    <div key={width} className="bone" style={{ width: `${width}%` }} aria-hidden="true" />
  ));
  return {
    title: recipientStates[page].label[words.language],
    ...(page === "find" || page === "parcel" ? { back: null } : {}),
    body: (
      <>
        <p role="status" className="quiet">
          {words.t("shell.busy")}
        </p>
        <div className="box col">{bones}</div>
        <div className="box col">{bones}</div>
      </>
    ),
  };
}
