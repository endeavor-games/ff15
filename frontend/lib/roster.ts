import type { Card } from "@/lib/types";
import { ROLE_INFO } from "./roles.ts";
import { displayRating } from "./tiers.ts";

/** Nome acessível da carta. Sem nota (modo às cegas), não diz o elo. */
export function cardLabel(card: Card, tierLabel: string): string {
  const rating = card.overall == null ? "nota oculta" : `nota ${displayRating(card.overall)}, ${tierLabel}`;
  return `${card.handle}, ${ROLE_INFO[card.role].label}, ${rating}, ${card.team_name}, ${card.league} ${card.season_year}`;
}

function shared(values: (string | null | undefined)[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const v of values) if (v) counts.set(v, (counts.get(v) ?? 0) + 1);
  return [...counts].filter(([, n]) => n > 1);
}

/** O que os cinco têm em comum, do grupo maior para o menor; no empate, país antes de equipe. */
export function chemistryFacts(cards: Card[], countryName: (country: string) => string): string[] {
  const facts = [
    ...shared(cards.map((c) => c.country)).map(([c, n]) => ({ n, text: `${n} jogadores ${countryName(c)}` })),
    ...shared(cards.map((c) => c.team_name)).map(([t, n]) => ({ n, text: `${n} jogadores da equipe ${t}` })),
  ].sort((a, b) => b.n - a.n);
  return facts.length ? facts.map((f) => f.text) : ["Nenhum jogador em comum de país ou equipe"];
}
