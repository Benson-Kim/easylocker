import { color, font, measure, space } from "../../theme/tokens";
import type { LabelWords } from "./model";

/** Sharp enough to print from, still small enough to send. */
const SCALE = 3;
const WIDTH = measure.asideWidth;
const INNER = WIDTH - 2 * space.md;
const SQUARE = INNER * 0.6;
const LONGEST = 1_000;

type Pen = CanvasRenderingContext2D;
interface Step {
  size: number;
  line: number;
}

function linesOf(pen: Pen, text: string): string[] {
  const lines: string[] = [];
  for (const word of text.split(" ")) {
    const longer = [lines.at(-1), word].filter(Boolean).join(" ");
    if (lines.length > 0 && pen.measureText(longer).width <= INNER) {
      lines[lines.length - 1] = longer;
    } else {
      lines.push(word);
    }
  }
  return lines;
}

function canvasOf(height: number): { canvas: HTMLCanvasElement; pen: Pen } {
  const canvas = document.createElement("canvas");
  canvas.width = WIDTH * SCALE;
  canvas.height = height * SCALE;
  const pen = canvas.getContext("2d");
  if (!pen) throw new Error("This browser cannot draw a picture");
  return { canvas, pen };
}

/** Draws from the top and returns where it ended. */
function draw(pen: Pen, words: LabelWords, square: HTMLCanvasElement): number {
  pen.scale(SCALE, SCALE);
  pen.fillStyle = color.surface;
  pen.fillRect(0, 0, WIDTH, LONGEST);
  pen.fillStyle = color.ink;
  pen.textBaseline = "top";

  let top: number = space.md;
  const write = (text: string, step: Step, weight: number) => {
    pen.font = `${weight} ${step.size}px ${font.family}`;
    for (const line of linesOf(pen, text)) {
      const isCentred = pen.textAlign === "center";
      pen.fillText(line, isCentred ? WIDTH / 2 : space.md, top, INNER);
      top += step.line;
    }
  };
  const rule = () => {
    pen.fillRect(space.md, top + space.xs, INNER, measure.edgeStrong);
    top += space.lg;
  };

  pen.font = `${font.bold} ${font.heading.size}px ${font.family}`;
  pen.textAlign = "end";
  pen.fillText(words.mark, WIDTH - space.md, top);
  pen.textAlign = "start";
  write(words.service, font.heading, font.bold);
  rule();
  pen.imageSmoothingEnabled = false;
  pen.drawImage(square, (WIDTH - SQUARE) / 2, top, SQUARE, SQUARE);
  top += SQUARE + space.sm;
  pen.textAlign = "center";
  write(words.code, font.heading, font.bold);
  pen.textAlign = "start";
  rule();
  write(words.recipient, font.lead, font.bold);
  write(words.phone, font.body, font.regular);
  top += space.sm;
  write(words.kind, font.lead, font.bold);
  write(words.destination, font.body, font.regular);
  top += space.sm;
  write(words.size, font.body, font.regular);
  return top + space.md;
}

/** The label as a picture, for a phone without a printer. `square` is the code on the page. */
export function drawLabel(words: LabelWords, square: HTMLCanvasElement): HTMLCanvasElement {
  // A long address needs more room, so the first drawing only finds out how much.
  const height = draw(canvasOf(LONGEST).pen, words, square);
  const { canvas, pen } = canvasOf(height);
  draw(pen, words, square);
  return canvas;
}

export function pictureOf(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error("The picture could not be made"))),
      "image/png",
    );
  });
}
