import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const code = fs.readFileSync("components/live/LiveMatch.tsx", "utf-8");

test("a partida fica dentro da página e para sozinha quando a aba some", () => {
  // Cabeçalho, título e rodapé do site continuam à vista.
  assert.doesNotMatch(code, /<dialog|showModal\(/);
  assert.match(code, /<section/);
  // Sem preventDefault, o mesmo Esc fecha o resumo que abre em seguida.
  assert.match(code, /"Escape"\) return;\s*e\.preventDefault\(\)/);
  assert.match(code, /visibilitychange/);
  assert.match(code, /cancelAnimationFrame\(/);
});

test("o dicionário não entra nas dependências: a partida não recomeça", () => {
  assert.match(code, /useMemo\(\(\) => buildScript\(game\), \[game\]\)/);
  assert.match(code, /\}, \[script, live\]\);/);
});

test("os lances chegam ao leitor de tela e os efeitos seguem a escolha salva", () => {
  assert.match(code, /aria-live="polite"/);
  const hook = fs.readFileSync("components/useEffectsOn.ts", "utf-8");
  assert.match(hook, /readEffects\(/);
  assert.match(hook, /saveEffects\(/);
});

test("a tela não conta quantos jogos a série terá nem sorteia nada", () => {
  assert.doesNotMatch(code, /de \$\{[^}]*games\.length/);
  assert.doesNotMatch(code, /Math\.random/);
});

test("o Mundial só mostra a rodada nova depois que a partida termina", () => {
  const page = fs.readFileSync("app/[lang]/manager/page.tsx", "utf-8");
  const playRound = page.slice(page.indexOf("async function playRound"), page.indexOf("return (", page.indexOf("async function playRound")));
  assert.doesNotMatch(playRound, /setTournament\(/);
  const screen = fs.readFileSync("components/manager/TournamentScreen.tsx", "utf-8");
  // Com partida ao vivo, atualiza no fim dela; sem, na hora.
  assert.match(screen, /function show\([^)]*\) \{\s*if \(next\) onUpdate\(next\)/);
  assert.match(screen, /<LiveMatch[\s\S]*onFinish=\{[\s\S]*?show\(watching\.next/);
  assert.match(screen, /setWatching\(\{ match: mine, live, next: result\.tournament \}\);\s*return;\s*\}\s*show\(result\.tournament/);
});

test("a partida do Mundial não recomeça quando a tela redesenha", () => {
  const screen = fs.readFileSync("components/manager/TournamentScreen.tsx", "utf-8");
  // A partida guarda a própria visão; recalcular a cada render reinicia o jogo.
  assert.match(screen, /live=\{watching\.live\}/);
});

test("aparelho lento pula quadros em vez de atrasar a partida", () => {
  const frame = Number(code.match(/const LONGEST_FRAME = ([\d.]+)/)[1]);
  assert.ok(frame >= 0.5, `quadro mais longo ${frame}s faz a partida andar mais devagar que o relógio abaixo de ${1 / frame} fps`);
});

test("Mundial e Partida rápida mostram a partida abaixo do título da página", () => {
  const screen = fs.readFileSync("components/manager/TournamentScreen.tsx", "utf-8");
  // Durante a partida, ela toma o lugar das abas (escondidas, não desmontadas); o botão de jogar some.
  assert.match(screen, /\{watching && \(\s*<LiveMatch[\s\S]*?<div hidden=\{!!watching\}>/);
  assert.match(screen, /\{!watching && \(\s*<div className=\{styles\.action\}>/);
  const quick = fs.readFileSync("app/[lang]/simulation/page.tsx", "utf-8");
  assert.match(quick, /<Title \/>\s*<LiveMatch/);
});
