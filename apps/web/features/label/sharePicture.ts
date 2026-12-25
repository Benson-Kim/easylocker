export type Shared = "shared" | "saved" | "dismissed";

function save(file: File): void {
  const address = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = address;
  link.download = file.name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(address));
}

/** Opens the phone's own share sheet. A browser without one saves the picture instead. */
export async function sharePicture(picture: Blob, name: string): Promise<Shared> {
  const file = new File([picture], name, { type: picture.type });
  const data = { files: [file] };
  if (!navigator.canShare?.(data)) {
    save(file);
    return "saved";
  }
  try {
    await navigator.share(data);
    return "shared";
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return "dismissed";
    save(file);
    return "saved";
  }
}
