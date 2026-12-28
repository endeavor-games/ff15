import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { en } from "../../lib/i18n/en.ts";
import { pt } from "../../lib/i18n/pt.ts";

const content = fs.readFileSync("components/Footer.tsx", "utf-8");

test("rodapé leva às páginas de texto, aos créditos, às fontes e ao admin", () => {
  for (const href of ["/como-jogar", "/sobre", "/faq", "/termos", "/privacidade", "/creditos", "/admin"])
    assert.ok(content.includes(`"${href}"`), href);
  assert.match(content, /Leaguepedia/);
  assert.match(content, /Oracle/);
  assert.match(content, /t\.footer\.legal/);
  for (const t of [pt, en]) assert.match(t.footer.legal, /Riot Games/);
});

test("rodapé não volta a ter números do acervo nem frase de propaganda", () => {
  assert.doesNotMatch(content, /Campeões Canônicos|100%|Hextech Engine|⚙|•/);
});
