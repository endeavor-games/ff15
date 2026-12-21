import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

test("PlayerCard usa as regras compartilhadas de nota, elo e nome acessível", () => {
  const code = fs.readFileSync("components/manager/PlayerCard.tsx", "utf-8");
  assert.match(code, /cardLabel\(/);
  assert.match(code, /displayRating\(/);
  assert.match(code, /getRankedTier\(card\.overall\)/);
  assert.doesNotMatch(code, /title=|OVR|region_code/);
});
