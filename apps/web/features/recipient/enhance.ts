/**
 * Everything the pages do in the browser. It is written into the page as it stands, so it uses
 * nothing from outside itself and nothing that phones of 2018 do not know. Without it every page
 * still works.
 */
export function enhance(): void {
  const SLOW_MS = 400;
  // Longer than an answer takes. After it the sending was stopped, and no browser tells the page so.
  const GIVE_UP_MS = 20_000;
  const GIVE_UP_WITH_PHOTOS_MS = 120_000;
  const one = (selector: string, inside: ParentNode = document) =>
    inside.querySelector<HTMLElement>(selector);
  const isAway = () => navigator.onLine === false;

  const bar = one("[data-offline]");
  const showBar = (isAsked: boolean) => {
    if (!bar) return;
    if (isAway()) bar.hidden = false;
    else if (!bar.hasAttribute("data-always")) bar.hidden = true;
    if (isAsked) bar.focus();
  };
  window.addEventListener("online", () => showBar(false));
  window.addEventListener("offline", () => showBar(false));
  showBar(false);

  const busy = one("[data-busy]");
  let slow = 0;
  const wait = () => {
    slow = window.setTimeout(() => {
      if (busy) busy.textContent = busy.getAttribute("data-busy");
    }, SLOW_MS);
  };
  const settle = () => {
    window.clearTimeout(slow);
    if (busy) busy.textContent = "";
    document.querySelectorAll("form").forEach((form) => form.removeAttribute("aria-busy"));
  };
  document.addEventListener("submit", (event) => {
    const form = event.target as HTMLFormElement;
    if (isAway() || form.getAttribute("aria-busy") === "true") {
      event.preventDefault();
      if (isAway()) showBar(true);
      return;
    }
    form.setAttribute("aria-busy", "true");
    wait();
    const hasPhotos = form.enctype === "multipart/form-data";
    window.setTimeout(settle, hasPhotos ? GIVE_UP_WITH_PHOTOS_MS : GIVE_UP_MS);
  });
  // Following a link without a network would lose the page that is still worth reading.
  document.addEventListener("click", (event) => {
    const link = (event.target as Element).closest("a");
    const path = link ? link.getAttribute("href") : null;
    if (!path || !/^[/?]/.test(path)) return;
    if (isAway()) {
      event.preventDefault();
      showBar(true);
    } else wait();
  });
  window.addEventListener("pageshow", settle);

  const arrived = one("[data-arrive]");
  if (arrived && !one("[autofocus]")) arrived.focus();

  const say = (inside: HTMLElement, which: string | null) => {
    inside.querySelectorAll<HTMLElement>("[data-when]").forEach((note) => {
      note.hidden = note.getAttribute("data-when") !== which;
    });
  };

  const photos = one("[data-photos]");
  if (photos) {
    photos.addEventListener("change", (event) => {
      const input = event.target as HTMLInputElement;
      const files = Array.prototype.slice.call(input.files || []) as File[];
      const largest = Number(photos.getAttribute("data-photos"));
      const strange = files.filter((file) => input.accept.split(",").indexOf(file.type) < 0)[0];
      const large = files.filter((file) => file.size > largest)[0];
      const why =
        files.length > Number(photos.getAttribute("data-most"))
          ? "many"
          : strange
            ? "kind"
            : large
              ? "large"
              : null;
      say(photos, why);
      if (!why) return;
      const words = one(`[data-when="${why}"] [data-words]`, photos);
      const name = (strange || large || { name: "" }).name;
      if (words) {
        words.textContent = (words.getAttribute("data-words") || "").split("{name}").join(name);
      }
      input.value = "";
    });
  }

  const place = one("[data-position]");
  const button = place ? one("button", place) : null;
  if (place && button && navigator.geolocation && window.isSecureContext) {
    place.hidden = false;
    const fields = place.querySelectorAll<HTMLInputElement>("input");
    const fill = (latitude: string, longitude: string) => {
      if (fields[0]) fields[0].value = latitude;
      if (fields[1]) fields[1].value = longitude;
    };
    button.addEventListener("click", () => {
      fill("", "");
      say(place, "busy");
      navigator.geolocation.getCurrentPosition(
        ({ coords }) => {
          const isWide = coords.accuracy > Number(place.getAttribute("data-position"));
          if (isWide) {
            const words = one("[data-metres]", place);
            const metres = String(Math.round(coords.accuracy));
            if (words) {
              words.textContent = (words.getAttribute("data-metres") || "")
                .split("{metres}")
                .join(metres);
            }
          } else fill(coords.latitude.toFixed(5), coords.longitude.toFixed(5));
          say(place, isWide ? "wide" : "found");
        },
        () => say(place, "refused"),
        { enableHighAccuracy: true, timeout: 20_000, maximumAge: 60_000 },
      );
    });
  }
}
