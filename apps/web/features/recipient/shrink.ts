/**
 * Makes photos small enough to send before they leave the phone, and drawing them again leaves out
 * where they were taken. It is written into the pages with a photo field as it stands, so it uses
 * nothing from outside itself. A photo it cannot draw goes on as it is, and the page says so.
 */
export function shrink(): void {
  const LONGEST_SIDE = 1_600;
  const QUALITY = 0.82;
  const GIVE_UP_MS = 20_000;
  const field = document.querySelector<HTMLElement>("[data-photos]");
  const input = field ? field.querySelector<HTMLInputElement>("input[type=file]") : null;
  if (!field || !input) return;
  const form = input.form;
  let turn = 0;
  let isOurs = false;

  const say = (which: string | null) =>
    field.querySelectorAll<HTMLElement>("[data-when]").forEach((note) => {
      note.hidden = note.getAttribute("data-when") !== which;
    });

  const sheet = (width: number, height: number) => {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const pen = canvas.getContext("2d");
    if (!pen) throw new Error("no canvas");
    pen.fillStyle = "#ffffff";
    pen.fillRect(0, 0, width, height);
    return { canvas, pen };
  };
  // Some browsers hand back noise in place of a drawing, so that nobody can tell phones apart.
  const drawsTrue = () => {
    const { data } = sheet(2, 2).pen.getImageData(0, 0, 2, 2);
    return Array.prototype.every.call(data, (value: number) => value > 250);
  };

  // An image tag turns a photo the right way up. Safari's faster way forgets to.
  const opened = (file: File) =>
    new Promise<HTMLImageElement>((resolve, reject) => {
      const reader = new FileReader();
      const picture = new Image();
      window.setTimeout(reject, GIVE_UP_MS);
      reader.onerror = reject;
      picture.onerror = reject;
      picture.onload = () => resolve(picture);
      reader.onload = () => {
        picture.src = String(reader.result);
      };
      reader.readAsDataURL(file);
    });

  const smaller = async (file: File): Promise<File> => {
    const picture = await opened(file);
    const { naturalWidth, naturalHeight } = picture;
    const scale = Math.min(1, LONGEST_SIDE / Math.max(naturalWidth, naturalHeight));
    const width = Math.max(1, Math.round(naturalWidth * scale));
    const height = Math.max(1, Math.round(naturalHeight * scale));
    const { canvas, pen } = sheet(width, height);
    pen.drawImage(picture, 0, 0, width, height);
    const drawn = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", QUALITY),
    );
    if (!drawn || drawn.type !== "image/jpeg") throw new Error("not drawn");
    return new File([drawn], `${file.name.replace(/\.[^.]*$/, "")}.jpg`, { type: "image/jpeg" });
  };

  const prepare = async (files: readonly File[]) => {
    const mine = (turn += 1);
    if (form) form.setAttribute("aria-busy", "true");
    say("busy");
    let isAsItWas = false;
    try {
      if (!drawsTrue()) throw new Error("noise");
      const ready = new DataTransfer();
      // One at a time, because three open photos are more than a small phone can hold.
      for (const file of files) {
        let next = file;
        try {
          next = await smaller(file);
        } catch {
          isAsItWas = true;
        }
        ready.items.add(next);
      }
      if (mine !== turn) return;
      input.files = ready.files;
    } catch {
      isAsItWas = true;
    }
    if (mine !== turn) return;
    if (form) form.removeAttribute("aria-busy");
    isOurs = true;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    isOurs = false;
    if (input.files && input.files.length > 0) say(isAsItWas ? "asItWas" : "ready");
  };

  field.addEventListener(
    "change",
    (event) => {
      if (isOurs) return;
      const files = Array.prototype.slice.call(input.files || []) as File[];
      const isPhoto = (file: File) => input.accept.split(",").indexOf(file.type) >= 0;
      turn += 1;
      if (form) form.removeAttribute("aria-busy");
      // The page itself refuses these, and says why.
      if (files.length === 0 || files.length > Number(field.getAttribute("data-most"))) return;
      if (!files.every(isPhoto)) return;
      event.stopPropagation();
      void prepare(files);
    },
    true,
  );
}
