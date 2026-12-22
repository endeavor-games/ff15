import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (p) => readFileSync(new URL(`../../${p}`, import.meta.url), "utf8");

test("o logo do time ocupa sempre a mesma caixa quadrada", () => {
  const src = read("components/TeamLogo.tsx");
  assert.match(src, /h-\[1\.1em\] w-\[1\.1em\]/);
  assert.match(src, /object-contain/);
  assert.doesNotMatch(src, /aspectRatio/);
});

test("o nome do time na carta não passa da borda", () => {
  const css = read("components/manager/PlayerCard.module.css");
  assert.match(css, /\.team \{[^}]*overflow: hidden;[^}]*text-overflow: ellipsis;/);
});
