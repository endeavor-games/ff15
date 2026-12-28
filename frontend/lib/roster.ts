import type { Card } from "@/lib/types";
import { countryCode } from "./flags.ts";
import type { Dict } from "./i18n/pt.ts";
import { displayRating, getRankedTier } from "./tiers.ts";

/** Nome acessível da carta. Sem nota (modo às cegas), não diz o elo. */
export function cardLabel(card: Card, t: Dict): string {
  const rating =
    card.overall == null
      ? t.card.hiddenRating
      : t.card.rating(displayRating(card.overall), t.tiers[getRankedTier(card.overall).id]);
  return `${card.handle}, ${t.roles[card.role]}, ${rating}, ${card.team_name}, ${card.league} ${card.season_year}`;
}

function shared(values: (string | null | undefined)[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const v of values) if (v) counts.set(v, (counts.get(v) ?? 0) + 1);
  return [...counts].filter(([, n]) => n > 1);
}

/** O que os cinco têm em comum, do grupo maior para o menor; no empate, país antes de equipe. */
export function chemistryFacts(cards: Card[], t: Dict): string[] {
  const facts = [
    ...shared(cards.map((c) => c.country)).map(([c, n]) => ({ n, text: t.draft.fromCountry(n, countryCode(c) ?? c) })),
    ...shared(cards.map((c) => c.team_name)).map(([team, n]) => ({ n, text: t.draft.fromTeam(n, team) })),
  ].sort((a, b) => b.n - a.n);
  return facts.length ? facts.map((f) => f.text) : [t.draft.nothingShared];
}

export function rerollText(left: number, t: Dict): string {
  return t.draft.rerolls(left);
}

export function runStatusLabel(status: string, t: Dict): string {
  return (t.runStatus as Record<string, string>)[status] ?? status;
}
