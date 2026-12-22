import type { Card } from "@/lib/types";
import { cardLabel } from "@/lib/roster";
import { displayRating, getRankedTier } from "@/lib/tiers";
import { TeamLogo } from "@/components/TeamLogo";
import { Flag } from "./Flag";
import { PlayerPhoto } from "./PlayerPhoto";
import { RoleIcon } from "./RoleIcon";
import styles from "./PlayerCard.module.css";

export interface PlayerCardProps {
  card: Card;
  /** Sem `onPick`, a carta é só leitura. */
  onPick?: () => void;
  /** Mouse ou foco entrou (true) ou saiu (false). */
  onAim?: (aimed: boolean) => void;
  disabled?: boolean;
}

/** Encolhe textos longos para caberem na largura da carta. */
const fit = (text: string, size: number, width: number) => ({
  fontSize: `${Math.min(size, width / text.length)}cqw`,
});

export function PlayerCard({ card, onPick, onAim, disabled }: PlayerCardProps) {
  const tier = getRankedTier(card.overall);
  const label = cardLabel(card, tier.label);
  const face = (
    <>
      <PlayerPhoto handle={card.handle} glow={tier.glow} shape="card" className={styles.photo} />
      {/* eslint-disable-next-line @next/next/no-img-element -- já em WebP no tamanho de uso */}
      <img src={`/img/frames/${tier.frame}.webp`} alt="" className={styles.frame} />
      <span className={styles.rating}>{displayRating(card.overall)}</span>
      <RoleIcon role={card.role} className={styles.role} />
      <Flag country={card.country} className={styles.flag} />
      <span className={styles.name} style={fit(card.handle, 12.6, 112)}>
        {card.handle}
      </span>
      <span className={styles.team} style={fit(card.team_name, 8, 150)}>
        <TeamLogo name={card.team_name} />
        {card.team_name}
      </span>
      <span className={styles.season}>
        {card.league}, {card.season_year}
      </span>
    </>
  );

  if (!onPick) {
    return (
      <div role="img" aria-label={label} className={styles.card}>
        {face}
      </div>
    );
  }
  return (
    <button
      type="button"
      aria-label={label}
      className={styles.card}
      disabled={disabled}
      onClick={onPick}
      onPointerEnter={() => onAim?.(true)}
      onPointerLeave={() => onAim?.(false)}
      onFocus={() => onAim?.(true)}
      onBlur={() => onAim?.(false)}
    >
      {face}
    </button>
  );
}
