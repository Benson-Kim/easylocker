import { describe, expect, test, vi } from "vitest";

import { type Drawing, fitted, LONGEST_SIDE, preparePhoto } from "./preparePhoto";

const photo = (bytes: number, type = "image/png") =>
  new File([new Uint8Array(bytes)], "IMG 2041.png", { type, lastModified: 7 });

/** A canvas that weighs one byte for every hundred points, and remembers how big it was. */
function drawing(width: number, height: number) {
  const drawn: { width: number; height: number }[] = [];
  const tools: Drawing = {
    open: vi.fn(async () => ({ width, height })),
    draw: (_, w, h) => {
      drawn.push({ width: w, height: h });
      return {
        toDataURL: () => "data:image/jpeg;base64,AA",
        toBlob: (done: (blob: Blob) => void) =>
          done(new Blob([new Uint8Array(Math.round((w * h) / 100))], { type: "image/jpeg" })),
      } as unknown as HTMLCanvasElement;
    },
  };
  return { tools, drawn };
}

describe("a photo before it is sent", () => {
  test("is made as small as the smallest print allows, and can be shown", async () => {
    const { tools, drawn } = drawing(4_000, 3_000);
    const { file, preview } = await preparePhoto(photo(4_000_000), tools);
    expect(drawn.at(-1)).toEqual({ width: LONGEST_SIDE, height: 1_200 });
    expect(file.size).toBeLessThan(400_000);
    expect(file).toMatchObject({ name: "IMG 2041.jpg", type: "image/jpeg", lastModified: 7 });
    expect(preview).toMatch(/^data:image/);
  });

  test("one that is small already is sent as it is", async () => {
    const small = photo(900);
    const { tools } = drawing(400, 300);
    expect((await preparePhoto(small, tools)).file).toBe(small);
    expect(fitted(400, 300, LONGEST_SIDE)).toEqual({ width: 400, height: 300 });
  });

  test("a document, or a photo this browser cannot open, is passed on untouched", async () => {
    const { tools } = drawing(1, 1);
    const paper = photo(10, "application/pdf");
    expect(await preparePhoto(paper, tools)).toEqual({ file: paper, preview: null });
    expect(tools.open).not.toHaveBeenCalled();
    const odd = photo(10, "image/heic");
    const failing = { ...tools, open: () => Promise.reject(new Error("no")) };
    expect(await preparePhoto(odd, failing)).toEqual({ file: odd, preview: null });
  });
});
