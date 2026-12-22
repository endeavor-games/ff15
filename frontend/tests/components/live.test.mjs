import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const code = fs.readFileSync("components/live/LiveMatch.tsx", "utf-8");

test("a partida abre como diálogo e para sozinha quando a aba some", () => {
  assert.match(code, /showModal\(/);
  assert.match(code, /visibilitychange/);
  assert.match(code, /cancelAnimationFrame\(/);
});

test("os lances chegam ao leitor de tela e os efeitos seguem a escolha salva", () => {
  assert.match(code, /aria-live="polite"/);
  assert.match(code, /readEffects\(/);
  assert.match(code, /saveEffects\(/);
});

test("a tela não conta quantos jogos a série terá nem sorteia nada", () => {
  assert.doesNotMatch(code, /de \$\{[^}]*games\.length/);
  assert.doesNotMatch(code, /Math\.random/);
});

test("o Mundial só mostra a rodada nova depois que a partida termina", () => {
  const page = fs.readFileSync("app/manager/page.tsx", "utf-8");
  const playRound = page.slice(page.indexOf("async function playRound"), page.indexOf("return (", page.indexOf("async function playRound")));
  assert.doesNotMatch(playRound, /setTournament\(/);
  const screen = fs.readFileSync("components/manager/TournamentScreen.tsx", "utf-8");
  // Com partida ao vivo, atualiza no fim dela; sem, na hora.
  assert.match(screen, /function show\([^)]*\) \{\s*if \(next\) onUpdate\(next\)/);
  assert.match(screen, /<LiveMatch[\s\S]*onFinish=\{[\s\S]*?show\(watching\.next/);
  assert.match(screen, /setWatching\(\{ match: mine, next: result\.tournament \}\);\s*return;\s*\}\s*show\(result\.tournament/);
});
