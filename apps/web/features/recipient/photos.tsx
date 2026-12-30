import type { Form } from "./page";
import { Note } from "./parts";
import type { Problem, View } from "./view";

export const MOST_PHOTOS = 3;
/** Three of these and the words stay under what the web server passes on. */
export const LARGEST_PHOTO_BYTES = 3 * 1024 * 1024;
const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"];
const LONGEST_FILE_NAME = 60;

/** An empty file field arrives as one file with no name. */
export const photosIn = (form: Form) => form.files("photos").filter(({ size }) => size > 0);

export function photoProblem(photos: readonly File[]): Problem | null {
  const say = (why: "large" | "many" | "kind", name = "") =>
    ({ kind: "photo", why, name: name.slice(0, LONGEST_FILE_NAME) }) as const;
  if (photos.length > MOST_PHOTOS) return say("many");
  const strange = photos.find(({ type }) => !PHOTO_TYPES.includes(type));
  if (strange) return say("kind", strange.name);
  const large = photos.find(({ size }) => size > LARGEST_PHOTO_BYTES);
  return large ? say("large", large.name) : null;
}

/** The script fills the name in, so the words come with a place for it. */
const NAME_LATER = "{name}";

export function PhotoField({ view: { words, attempt } }: { view: View }) {
  const { t } = words;
  const problem = attempt?.problem?.kind === "photo" ? attempt.problem : null;
  const notes = [
    ["large", t("photos.large"), t("photos.large.body", { name: problem?.name ?? NAME_LATER })],
    ["kind", t("photos.kind"), t("photos.kind.body", { name: problem?.name ?? NAME_LATER })],
    ["many", t("photos.many", { count: MOST_PHOTOS }), t("photos.many.body")],
  ] as const;
  return (
    <div className="field" data-photos={LARGEST_PHOTO_BYTES} data-most={MOST_PHOTOS}>
      <label htmlFor="photos">
        {t("photos")} <span className="quiet">{t("photos.optional", { count: MOST_PHOTOS })}</span>
      </label>
      {attempt?.photos ? (
        <Note tone="attention" icon="picture" title={t("photos.again")}>
          <p>{t("photos.again.body")}</p>
        </Note>
      ) : null}
      {notes.map(([why, title, body]) => (
        <Note
          key={why}
          tone="attention"
          icon="picture"
          title={title}
          shownWhen={why}
          isHidden={problem?.why !== why}
          isNews={problem?.why === why}
        >
          <p data-words={body}>{body}</p>
        </Note>
      ))}
      <Note tone="neutral" icon="picture" title={t("photos.busy")} shownWhen="busy" isHidden />
      <Note tone="done" icon="done" title={t("photos.ready")} shownWhen="ready" isHidden>
        <p>{t("photos.ready.body")}</p>
      </Note>
      <Note tone="neutral" icon="picture" title={t("photos.asItWas")} shownWhen="asItWas" isHidden>
        <p>{t("photos.place")}</p>
      </Note>
      <noscript>
        <p className="quiet">{t("photos.place")}</p>
      </noscript>
      <input id="photos" name="photos" type="file" accept={PHOTO_TYPES.join(",")} multiple />
    </div>
  );
}
