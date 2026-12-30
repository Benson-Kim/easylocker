import { contact } from "../contact";
import { type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import {
  Actions,
  Ask,
  Box,
  Choices,
  Done,
  Facts,
  Go,
  Icon,
  Note,
  Press,
  TextBox,
  TextField,
  TextLink,
} from "../parts";
import type { DoorAddress, DoorPlace, TypedAddress } from "../port";
import type { View } from "../view";

/** Wider than this, a position sends a rider to the wrong street. */
export const WIDEST_POSITION_METRES = 100;
const LONGEST_AREA = 120;

function positionIn(latitude: string, longitude: string): TypedAddress["position"] {
  const position = { latitude: Number(latitude), longitude: Number(longitude) };
  const isPosition =
    latitude !== "" &&
    longitude !== "" &&
    Math.abs(position.latitude) <= 90 &&
    Math.abs(position.longitude) <= 180;
  return isPosition ? position : null;
}

async function correct({ port, form, key, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const area = form.text("area").trim();
  const near = form.text("near").trim();
  if (area === "") return wrong("area", t("door.form.areaMissing"));
  if (near === "") return wrong("near", t("door.form.nearMissing"));
  const position = positionIn(form.text("latitude"), form.text("longitude"));
  await port.correctDoor({ area, near, position }, key);
  return { go: "door" };
}

async function choose({ port, form, key, view }: Asked): Promise<Outcome> {
  switch (form.text("which")) {
    case "given":
    case "lastTime":
      await port.confirmDoor(form.text("which") as "given" | "lastTime", key);
      return { go: "door" };
    case "else":
      return { go: "door", step: { step: "correct" } };
    default:
      return wrong("which", view.words.t("chooseOne"));
  }
}

function AddressFacts({ address, words: { t } }: { address: DoorAddress; words: View["words"] }) {
  return (
    <Facts
      facts={[
        [t("door.area"), address.area],
        [t("door.near"), address.near],
      ]}
    />
  );
}

/** The words are enough. The position is offered only where a script can ask the phone for it. */
function Position({ view: { words, position } }: { view: View }) {
  const { t } = words;
  const metres = position?.kind === "wide" ? position.metres : "{metres}";
  return (
    <div data-position={WIDEST_POSITION_METRES} hidden={!position}>
      <Box title={t("door.pin.title")}>
        <p>{t("door.pin.body")}</p>
        <input type="hidden" name="latitude" />
        <input type="hidden" name="longitude" />
        <Note tone="neutral" icon="clock" title={t("door.pin.busy")} shownWhen="busy" isHidden />
        <Note tone="done" icon="aim" title={t("door.pin.found")} shownWhen="found" isHidden>
          <p>{t("door.pin.found.body")}</p>
        </Note>
        <Note
          tone="neutral"
          icon="aim"
          title={t("door.pin.refused")}
          shownWhen="refused"
          isHidden={position?.kind !== "refused"}
        >
          <p>{t("door.pin.refused.body")}</p>
        </Note>
        <Note
          tone="attention"
          icon="aim"
          title={t("door.pin.wide")}
          shownWhen="wide"
          isHidden={position?.kind !== "wide"}
        >
          <p data-metres={t("door.pin.wide.body")}>{t("door.pin.wide.body", { metres })}</p>
        </Note>
        <button type="button" className="btn">
          <Icon name="aim" />
          <span>{t("door.pin.use")}</span>
        </button>
      </Box>
    </div>
  );
}

function correctForm(address: DoorAddress, view: View): Shown {
  const { words } = view;
  const { t } = words;
  return {
    title: t("door.form.title"),
    body: (
      <Ask view={view}>
        <TextField
          view={view}
          name="area"
          label={t("door.form.area")}
          initial={address.area}
          longest={LONGEST_AREA}
        />
        <TextBox
          view={view}
          name="near"
          label={t("door.form.near")}
          hint={t("door.form.near.hint")}
          initial={address.near}
        />
        <Position view={view} />
        <Press action="correct" look="main">
          {t("door.save")}
        </Press>
      </Ask>
    ),
  };
}

function asking(place: Extract<DoorPlace, { kind: "asking" }>, view: View): Shown {
  const { words, href } = view;
  const { t } = words;
  const { seller, address, hasPin, lastTime } = place;
  if (lastTime) {
    return {
      title: t("door.title"),
      body: (
        <Ask view={view}>
          <Choices
            view={view}
            name="which"
            legend={t("door.choose")}
            initial="given"
            choices={[
              {
                value: "given",
                label: address.area,
                note: t("door.option.given", { near: address.near, seller }),
              },
              {
                value: "lastTime",
                label: t("door.option.last"),
                note: t("door.option.last.note", { day: words.day(lastTime.at) }),
              },
              {
                value: "else",
                label: t("door.option.else"),
                note: t("door.option.else.note"),
              },
            ]}
          />
          <Press action="choose" look="main">
            {t("door.bring")}
          </Press>
        </Ask>
      ),
    };
  }
  return {
    title: t("door.title"),
    body: (
      <>
        <Box title={t("door.given", { seller })}>
          <AddressFacts address={address} words={words} />
          {hasPin ? (
            <p className="row">
              <Icon name="pin" />
              <span>{t("door.pin")}</span>
            </p>
          ) : null}
        </Box>
        <Ask view={view}>
          <Actions>
            <Press action="confirm" look="main">
              {t("door.right")}
            </Press>
            <Go to={href("door", { step: "correct" })} icon="edit">
              {t("door.correct")}
            </Go>
          </Actions>
        </Ask>
        <p>{t("door.nobody")}</p>
        <TextLink to={href("place")}>{t("door.toShop")}</TextLink>
      </>
    ),
  };
}

export const doorPage = definePage<DoorPlace>({
  id: "door",
  needs: "owner",
  load: (port) => port.doorPlace(),
  offline: (_, { words }) => words.runs("door.offline", { menu: contact.menu }),
  failed: { save: ["door.failed.title", "door.failed.body"] },
  acts: {
    confirm: async ({ port, key }) => {
      await port.confirmDoor("given", key);
      return { go: "door" };
    },
    choose,
    correct,
  },
  show: (place, view) => {
    const { words, href, step, attempt } = view;
    const { t } = words;
    if (step.step === "correct" || attempt?.action === "correct") {
      return correctForm(place.address, view);
    }
    switch (place.kind) {
      case "asking":
        return asking(place, view);
      case "confirmed":
        return {
          title: t("door.done"),
          mark: <Done />,
          body: (
            <>
              <Box title={t("door.done.sees")}>
                <AddressFacts address={place.address} words={words} />
              </Box>
              <p>{t("door.done.body")}</p>
              <TextLink to={href("door", { step: "correct" })}>{t("door.change")}</TextLink>
            </>
          ),
        };
      case "riderLeft": {
        const { riderName: rider, riderPhone } = place;
        return {
          title: t("door.left", { rider }),
          body: (
            <>
              <p>{t("door.left.body")}</p>
              <Actions>
                <Go to={`tel:${riderPhone.replace(/\s/g, "")}`} look="main" icon="phone">
                  {t("rider.call", { rider })}
                </Go>
                <Go to={href("door", { step: "correct" })} icon="edit">
                  {t("door.left.send", { rider })}
                </Go>
              </Actions>
              <p>{t("door.left.faster", { rider })}</p>
            </>
          ),
        };
      }
    }
  },
});
