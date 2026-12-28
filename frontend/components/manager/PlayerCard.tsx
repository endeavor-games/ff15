import type { Card } from "@/lib/types";
import { cardLabel } from "@/lib/roster";
import { displayRating, getRankedTier } from "@/lib/tiers";
import { useT } from "@/components/I18n";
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
  /** Com número, a carta chega virada e desvira depois desses ms. Sem ele, já vem de frente. */
  dealt?: number;
}

/** Duração da virada em ms (metade some o verso, metade mostra a frente). */
const FLIP = 420;

/** Encolhe textos longos para caberem na largura da carta. */
const fit = (text: string, size: number, width: number) => ({
  fontSize: `${Math.min(size, width / text.length)}cqw`,
});

export function PlayerCard({ card, onPick, onAim, disabled, dealt }: PlayerCardProps) {
  const tier = getRankedTier(card.overall);
  const label = cardLabel(card, useT());
  const face = (
    <>
      <PlayerPhoto handle={card.handle} glow={tier.glow} shape="card" className={styles.photo} />
      {/* eslint-disable-next-line @next/next/no-img-element -- já em WebP no tamanho de uso */}
      <img src={`/img/frames/${tier.frame}.webp`} alt="" className={styles.frame} />
      <span className={styles.rating}>{displayRating(card.overall)}</span>
      <RoleIcon role={card.role} className={styles.role} />
      <Flag country={card.country} className={styles.flag} />
      <span className={styles.name} style={fit(card.handle, 11, 112)}>
        {card.handle}
      </span>
      <span className={styles.team} style={fit(card.team_name, 7, 150)}>
        <TeamLogo name={card.team_name} />
        {card.team_name}
      </span>
      <span className={styles.season}>
        {card.league}, {card.season_year}
      </span>
    </>
  );

  const content =
    dealt === undefined ? (
      face
    ) : (
      <>
        {/* O verso é só a moldura cega: nada da carta aparece antes de virar. */}
        <span data-back aria-hidden="true" className={styles.back} style={{ animationDelay: `${dealt}ms` }}>
          {/* eslint-disable-next-line @next/next/no-img-element -- já em WebP no tamanho de uso */}
          <img src={`/img/frames/${getRankedTier(null).frame}.webp`} alt="" className={styles.frame} />
        </span>
        <span className={styles.front} style={{ animationDelay: `${dealt + FLIP / 2}ms` }}>
          {face}
        </span>
      </>
    );

  if (!onPick) {
    return (
      <div role="img" aria-label={label} className={styles.card}>
        {content}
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
      {content}
    </button>
  );
}
