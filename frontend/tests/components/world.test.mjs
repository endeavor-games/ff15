import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const read = (p) => fs.readFileSync(p, "utf-8");
const table = read("components/GroupTable.tsx");
const bracketCss = read("components/Bracket.module.css");
const leagues = read("app/[lang]/leagues/page.tsx");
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
test("a cena de campeão sai com clique ou Esc e não passa de 2,5 s", () => {
  assert.match(world, /t\.worlds\.champion\b/);
  assert.match(world, /"Escape"/);
  assert.match(world, /2500/);
});
test("seu time é azul na lista de partidas do Mundial", () => {
  assert.doesNotMatch(world, /#c8aa6e/);
});
test("o Esc da cena de campeão é isolado e o resultado da final abre depois dela", () => {
  assert.match(world, /capture: true/);
  assert.match(world, /stopPropagation\(\)/);
  assert.match(world, /setChampion\(match\)/);
  assert.match(world, /setOpened\(champion\)/);
});

test("tabela e chave ficam montadas durante a partida, para animar na volta", () => {
  assert.match(world, /\{watching && \(\s*<LiveMatch/);
  assert.match(world, /<div hidden=\{!!watching\}>/);
  assert.doesNotMatch(world, /watching \? \(/);
  // O diálogo modal fora do bloco escondido: senão a página fica inerte no replay.
  assert.match(world, /<\/div>\s*(\{\/\*[^*]*\*\/\}\s*)?\{!watching && \(\s*<MatchDialog/);
});
test("o resultado abre depois de a tabela deslizar", () => {
  assert.match(world, /setTimeout\(\(\) => setOpened\(match\), 700\)/);
  assert.match(world, /clearTimeout\(/);
});
test("a cena de campeão fecha quando os efeitos desligam", () => {
  assert.match(world, /if \(!on\) onClose\(\);/);
});
test("os links do Mundial não grudam", () => {
  assert.match(world, /flex flex-wrap gap-x-6">\s*<button[^>]*onClick=\{onLeave\}>\s*\{t\.draft\.seeDrafts\}\s*<\/button>\s*\{!watching && <EffectsToggle/);
});
