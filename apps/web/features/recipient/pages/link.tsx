import { type Asked, definePage, type Outcome } from "../page";
import { Ask, Press } from "../parts";

async function openIt({ port, key }: Asked): Promise<Outcome> {
  return (await port.openLink(key)) ? { go: "parcel" } : { go: "find", step: { step: "old-link" } };
}

/** What stands behind a link that the seller passed on. Loading it opens nothing. */
export const linkPage = definePage<null>({
  id: "link",
  needs: "nobody",
  load: () => Promise.resolve(null),
  offline: (_, { words }) => words.runs("other.offline"),
  failed: { save: ["link.failed.title", "link.failed.body"] },
  acts: { openIt },
  show: (_, view) => {
    const { t } = view.words;
    return {
      title: t("link.title"),
      back: null,
      body: (
        <>
          <p>{t("link.body")}</p>
          <Ask view={view}>
            <Press action="openIt" look="main">
              {t("link.open")}
            </Press>
          </Ask>
          <p>{t("link.never")}</p>
        </>
      ),
    };
  },
});
