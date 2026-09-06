import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

test("Footer.tsx contém métricas do acervo e links institucionais", () => {
  const content = fs.readFileSync("components/Footer.tsx", "utf-8");
  assert.match(content, /Ligas Oficiais/i);
  assert.match(content, /Equipes Reais/i);
  assert.match(content, /Pro-Players Autênticos/i);
  assert.match(content, /Campeões Canônicos/i);
  assert.match(content, /\/como-jogar/);
  assert.match(content, /\/sobre/);
  assert.match(content, /\/faq/);
  assert.match(content, /\/termos/);
  assert.match(content, /\/privacidade/);
  assert.match(content, /\/admin/);
  assert.match(content, /Riot Games/);
});

