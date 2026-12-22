import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const read = (p) => fs.readFileSync(p, "utf-8");
const draft = read("components/manager/DraftScreen.tsx");
const card = read("components/manager/PlayerCard.tsx");
const draftCss = read("components/manager/DraftScreen.module.css");
const cardCss = read("components/manager/PlayerCard.module.css");
const boardCss = read("components/manager/RiftBoard.module.css");

test("o draft segue a chave de efeitos e oferece desligar", () => {
  assert.match(draft, /useEffectsOn\(\)/);
  assert.match(draft, /<EffectsToggle/);
});
test("o verso da carta não carrega nota, nome nem foto", () => {
  const back = card.match(/data-back[\s\S]*?<\/(div|span)>/)[0];
  assert.doesNotMatch(back, /overall|handle|PlayerPhoto|displayRating/);
});
test("nenhum movimento se repete sozinho", () => {
  for (const css of [draftCss, cardCss, boardCss]) assert.doesNotMatch(css, /infinite/);
});
test("o seu time é azul", () => {
  for (const css of [draftCss, boardCss]) assert.doesNotMatch(css, /#0ac8b9/i);
});
