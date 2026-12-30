/** Long enough to read the smallest print on an identity card, at a tenth of what a phone takes. */
export const LONGEST_SIDE = 1_600;
const PREVIEW_SIDE = 640;
const QUALITY = 0.82;
const TYPE = "image/jpeg";

export interface PreparedPhoto {
  file: File;
  /** The picture itself, for showing. Null for a file no browser can draw, such as a PDF. */
  preview: string | null;
}

/** What drawing needs from the browser. */
export interface Drawing {
  open: (file: File) => Promise<{ width: number; height: number }>;
  draw: (picture: unknown, width: number, height: number) => HTMLCanvasElement;
}

/**
 * An image tag turns a photo the right way up. Safari's `createImageBitmap` forgets to when it is
 * given a file. The picture comes as `data:`, because the content policy lets in no `blob:`.
 */
async function openedByTag(file: File): Promise<HTMLImageElement> {
  const reader = new FileReader();
  const source = new Promise<string>((resolve, reject) => {
    reader.onerror = reject;
    reader.onload = () => resolve(String(reader.result));
  });
  reader.readAsDataURL(file);
  const picture = new Image();
  picture.src = await source;
  await picture.decode();
  return picture;
}

const browser: Drawing = {
  open: openedByTag,
  draw: (picture, width, height) => {
    const canvas = document.createElement("canvas");
    Object.assign(canvas, { width, height });
    const context = canvas.getContext("2d");
    if (!context) throw new Error("This browser cannot draw");
    context.fillStyle = "white";
    context.fillRect(0, 0, width, height);
    context.imageSmoothingQuality = "high";
    context.drawImage(picture as HTMLImageElement, 0, 0, width, height);
    return canvas;
  },
};

export function fitted(width: number, height: number, longest: number) {
  const scale = Math.min(1, longest / Math.max(width, height));
  return { width: Math.round(width * scale), height: Math.round(height * scale) };
}

const blobOf = (canvas: HTMLCanvasElement) =>
  new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, TYPE, QUALITY));

/**
 * Makes a photo small enough for a slow network before it leaves the phone. Whatever cannot be
 * drawn here is passed on as it is: the server, not this page, decides if it is good enough.
 */
export async function preparePhoto(file: File, drawing: Drawing = browser): Promise<PreparedPhoto> {
  if (!file.type.startsWith("image/")) return { file, preview: null };
  try {
    const picture = await drawing.open(file);
    const at = (longest: number) => {
      const { width, height } = fitted(picture.width, picture.height, longest);
      return drawing.draw(picture, width, height);
    };
    const preview = at(PREVIEW_SIDE).toDataURL(TYPE, QUALITY);
    const blob = await blobOf(at(LONGEST_SIDE));
    if (!blob || blob.size >= file.size) return { file, preview };
    const name = `${file.name.replace(/\.[^.]+$/, "")}.jpg`;
    const { lastModified } = file;
    return { file: new File([blob], name, { type: TYPE, lastModified }), preview };
  } catch {
    return { file, preview: null };
  }
}
