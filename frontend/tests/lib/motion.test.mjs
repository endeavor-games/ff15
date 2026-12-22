import test from "node:test";
import assert from "node:assert/strict";
import { dealDelay, countUp, shifts, play } from "../../lib/motion.ts";

test("cada carta entra 90 ms depois da anterior", () => {
  assert.deepEqual([0, 1, 4].map(dealDelay), [0, 90, 360]);
});
test("a contagem sai de 0, chega ao valor em 600 ms e não passa dele", () => {
  assert.equal(countUp(87, 0), 0);
  assert.equal(countUp(87, 600), 87);
  assert.equal(countUp(87, 900), 87);
  const mid = countUp(87, 300);
  assert.ok(mid > 43 && mid < 87); // ease-out: mais da metade na metade do tempo
});
test("a reordenação diz quantas linhas cada time andou", () => {
  assert.deepEqual(shifts(["a", "b", "c"], ["b", "a", "c"]), { a: 1, b: -1 });
});
test("sem efeitos, play termina na hora e não anima", async () => {
  let called = false;
  await play({ animate: () => { called = true; } }, [], {}, false);
  assert.equal(called, false);
});
