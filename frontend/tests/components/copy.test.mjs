import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

// A marca lateral da linha do usuário (inset 2px) não é brilho.
const BANNED =
  /OVR|•|→|&rarr;|←|&larr;|Suíça|344|50 a 99|100%\s+\p{L}|shadow-\[(?!inset_2px_0_)|lol-btn|lol-frame|lol-corner|\p{Extended_Pictographic}/u;

test("as telas não voltam a ter selos, setas, brilho, emoji nem frases antigas", () => {
  const found = ["app", "components"]
    .flatMap((dir) => fs.readdirSync(dir, { recursive: true }).map((f) => `${dir}/${f}`.replaceAll("\\", "/")))
    .filter((f) => /\.(tsx|css)$/.test(f) && !f.includes("/admin/"))
    .flatMap((f) =>
      fs
        .readFileSync(f, "utf-8")
        .split("\n")
        .flatMap((line, i) => (BANNED.test(line) ? [`${f}:${i + 1} ${line.match(BANNED)[0]}`] : [])),
    );
  assert.deepEqual(found, []);
});
