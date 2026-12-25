// @vitest-environment happy-dom
import { act, cleanup, fireEvent, screen } from "@testing-library/react";
import { createElement, useState } from "react";
import { afterEach, expect, test, vi } from "vitest";

import type { PreparedPhoto } from "../lib/preparePhoto";
import { button, showPage } from "../lib/testing/page";
import { DocumentUpload } from "./DocumentUpload";

const picture = "data:image/jpeg;base64,AA";
vi.mock("next/navigation", () => ({ useServerInsertedHTML: () => undefined }));
vi.mock("../lib/preparePhoto", () => ({
  preparePhoto: async (file: File) => ({ file, preview: picture }),
}));
afterEach(cleanup);

function Page() {
  const [photo, setPhoto] = useState<PreparedPhoto | null>(null);
  return createElement(DocumentUpload, {
    label: "National ID, front",
    hint: "In good light.",
    check: "Can you read every word?",
    fileName: photo?.file.name ?? null,
    preview: photo?.preview ?? null,
    onFile: setPhoto,
  });
}

test("a photo is shown once it is taken, with a way to take it again beside it", async () => {
  showPage(createElement(Page));
  expect(screen.queryByRole("img")).toBeNull();
  const camera = document.querySelector("input[capture]") as HTMLInputElement;
  await act(async () => {
    fireEvent.change(camera, {
      target: { files: [new File(["x"], "id.jpg", { type: "image/jpeg" })] },
    });
    await Promise.resolve();
  });
  const shown = screen.getByRole("img", { name: "National ID, front: your photo" });
  expect(shown.getAttribute("src")).toBe(picture);
  expect(screen.getByText("Can you read every word?")).toBeTruthy();
  expect(button("National ID, front: Take it again")).toBeTruthy();
});
