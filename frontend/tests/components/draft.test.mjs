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

test("a escolha vai à API antes da carta voar", () => {
  // onPick é chamado no mesmo clique; a animação não fica no caminho
  assert.match(draft, /onPick\(card\.player_season_id\);[\s\S]{0,200}fly\(/);
});
test("o time completo conta a nota só quando ela existe", () => {
  assert.match(draft, /countUp\(/);
  assert.match(draft, /displayRating\(/); // às cegas continua "?"
});
test("o mapa marca cada posição para a carta achar o destino", () => {
  assert.match(read("components/manager/RiftBoard.tsx"), /data-spot=\{role\}/);
});

test("o fill da saída das cartas é cancelado sempre que o pedido termina", () => {
  assert.match(draft, /if \(busy !== null\) return;[\s\S]{0,400}querySelectorAll\("li"\)[\s\S]{0,80}cancel\(\)[\s\S]{0,200}f\.count === picked\.length\) f\.anim/);
});
test("a contagem fica fora do leitor de tela", () => {
  assert.match(draft, /aria-hidden="true">\{countUp\(/);
  assert.match(draft, /sr-only">\{displayRating\(v\)\}/);
});

test("o início entrega as três cartas com o atraso de entrada", () => {
  assert.match(read("components/HomeCards.tsx"), /dealt=\{on \? dealDelay\(i\) : undefined\}/);
  assert.match(read("app/page.tsx"), /HomeCards/);
});
