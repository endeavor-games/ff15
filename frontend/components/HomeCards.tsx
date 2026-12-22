"use client";

import type { Card } from "@/lib/types";
import { dealDelay } from "@/lib/motion";
import { PlayerCard } from "@/components/manager/PlayerCard";
import { useEffectsOn } from "@/components/useEffectsOn";

export function HomeCards({ cards }: { cards: Card[] }) {
  const [on] = useEffectsOn();
  return (
    <>
      {cards.map((card, i) => (
        <li key={card.player_season_id} className="max-sm:last:hidden">
          <PlayerCard card={card} dealt={on ? dealDelay(i) : undefined} />
        </li>
      ))}
    </>
  );
}
