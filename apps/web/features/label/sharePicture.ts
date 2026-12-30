import { saveFile } from "../../lib/saveFile";

export type Shared = "shared" | "saved" | "dismissed";

/** Opens the phone's own share sheet. A browser without one saves the picture instead. */
export async function sharePicture(picture: Blob, name: string): Promise<Shared> {
  const file = new File([picture], name, { type: picture.type });
  const data = { files: [file] };
  if (!navigator.canShare?.(data)) {
    saveFile(file);
    return "saved";
  }
  try {
    await navigator.share(data);
    return "shared";
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return "dismissed";
    saveFile(file);
    return "saved";
  }
}
