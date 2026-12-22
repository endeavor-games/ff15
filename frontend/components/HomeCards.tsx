"use client";

import { useSyncExternalStore } from "react";
import type { Card } from "@/lib/types";
import { dealDelay } from "@/lib/motion";
import { PlayerCard } from "@/components/manager/PlayerCard";
import { useEffectsOn } from "@/components/useEffectsOn";

const noop = () => () => {};

export function HomeCards({ cards }: { cards: Card[] }) {
  const [on] = useEffectsOn();
  // Escondidas até hidratar: o HTML do servidor não sabe se as cartas viram ou já chegam abertas.
  const hydrated = useSyncExternalStore(noop, () => true, () => false);
  return (
    <>
      {cards.map((card, i) => (
        <li key={card.player_season_id} className="max-sm:last:hidden" style={hydrated ? undefined : { visibility: "hidden" }}>
          <PlayerCard card={card} dealt={on ? dealDelay(i) : undefined} />
        </li>
      ))}
    </>
  );
}
