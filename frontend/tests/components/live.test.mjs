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
