// Astral Age — make.fun house entrypoint (Node 22, standard library only).
//
// The video itself (video.mp4) and its 8-still sheet (keyframes.jpg) are
// built on the author's own machine by generate.py, which draws every frame
// procedurally and synthesises every sound from scratch. This entrypoint's
// only job in the make.fun sandbox is to hand the sheet in: copy
// keyframes.jpg to /output/entry.png and print that path.
//
// No network, no dependencies, no signing: it only copies one local file.
import { copyFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sheet = join(here, "keyframes.jpg");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const out = join(outDir, "entry.png");

if (!existsSync(sheet)) {
  throw new Error(`keyframes.jpg not found next to main.ts (${sheet})`);
}
copyFileSync(sheet, out);
console.log(out);
