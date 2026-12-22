import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const read = (p) => fs.readFileSync(p, "utf-8");
const table = read("components/GroupTable.tsx");
const bracketCss = read("components/Bracket.module.css");
const leagues = read("app/leagues/page.tsx");
const world = read("components/manager/TournamentScreen.tsx");

test("seu time é azul na tabela e na chave", () => {
  assert.match(table, /#3fc1e0/);
  assert.match(bracketCss, /\.user[^}]*#3fc1e0/);
});
test("as ligas não animam e o Mundial anima", () => {
  assert.doesNotMatch(leagues, /animate=/);
  assert.match(world, /animate=\{on\}/);
  assert.match(world, /<EffectsToggle/);
});
