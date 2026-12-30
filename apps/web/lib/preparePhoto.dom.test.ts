// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { preparePhoto } from "./preparePhoto";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test("a photo is opened by an image tag, which is the one that turns it the right way up", async () => {
  const forgetful = vi.fn();
  vi.stubGlobal("createImageBitmap", forgetful);
  const sources: string[] = [];
  vi.stubGlobal(
    "Image",
    class {
      width = 3_000;
      height = 4_000;
      decode = async () => undefined;
      set src(source: string) {
        sources.push(source);
      }
    },
  );
  const drawImage = vi.fn();
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({
    fillRect: () => undefined,
    drawImage,
  } as never);
  vi.spyOn(HTMLCanvasElement.prototype, "toDataURL").mockReturnValue("data:image/jpeg,x");
  vi.spyOn(HTMLCanvasElement.prototype, "toBlob").mockImplementation((done) =>
    done(new Blob(["x"], { type: "image/jpeg" })),
  );
  const { file } = await preparePhoto(new File(["a photo"], "id.png", { type: "image/png" }));
  expect(forgetful).not.toHaveBeenCalled();
  expect(sources).toEqual([expect.stringMatching(/^data:image\/png/)]);
  expect(drawImage.mock.calls.at(-1)?.slice(3)).toEqual([1_200, 1_600]);
  expect(file.name).toBe("id.jpg");
});
