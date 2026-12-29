"use client";

import { useLayoutEffect, useRef } from "react";
import type { Round, TieSide } from "@/lib/bracket";
import { play } from "@/lib/motion";
import styles from "./Bracket.module.css";
import { useT } from "./I18n";
import { TeamLogo } from "./TeamLogo";

interface BracketProps {
  rounds: Round[];
  /** Com ele, jogos já disputados ganham "Ver partida". */
  onOpen?: (tieId: string) => void;
  /** Com ele, o vencedor que acabou de aparecer segue para a próxima rodada. */
  animate?: boolean;
}

function Side({ side }: { side: TieSide | null }) {
  const t = useT();
  if (!side) return <div className={styles.side}>{t.bracket.tbd}</div>;
  return (
    <div data-team={side.name} className={`${styles.side} ${side.won ? styles.won : ""} ${side.isUser ? styles.user : ""}`}>
      <span>
        <TeamLogo name={side.name} />
        {side.name}
        {side.won && <span className="sr-only">{t.match.wonNote}</span>}
      </span>
      {side.score !== null && <span className="tabular-nums">{side.score}</span>}
    </div>
  );
}

export function Bracket({ rounds, onOpen, animate = false }: BracketProps) {
  const t = useT();
  const root = useRef<HTMLDivElement>(null);
  // Quem já tinha vencedor na montagem anterior, por confronto.
  const decided = useRef<Record<string, boolean> | null>(null);

  useLayoutEffect(() => {
    const prev = decided.current;
    decided.current = {};
    rounds.forEach((round, i) => {
      round.ties.forEach((tie) => {
        const winner = [tie.a, tie.b].find((s) => s?.won);
        decided.current![tie.id] = !!winner;
        if (!animate || !prev || !winner || prev[tie.id] !== false) return;
        // A linha cresce até a próxima rodada; o nome chega depois, na vaga seguinte.
        const li = root.current?.querySelector(`[data-tie="${tie.id}"]`);
        const next = root.current?.querySelectorAll("section")[i + 1];
        const spot = Array.from(next?.querySelectorAll("[data-team]") ?? []).find((e) => e.getAttribute("data-team") === winner.name);
        if (next) void play(li ?? null, [{ scale: "0 1", transformOrigin: "left" }], { duration: 300, pseudoElement: "::after", fill: "backwards" }, true);
        void play(spot ?? null, [{ opacity: 0, translate: "0 8px" }], { duration: 300, delay: 300, fill: "backwards" }, true);
      });
    });
  });

  return (
    <div ref={root} className={styles.bracket}>
      {rounds.map((round, i) => (
        <section
          key={round.title}
          className={`${styles.round} ${round.ties.length > (rounds[i + 1]?.ties.length ?? Infinity) ? styles.pairs : ""}`}
        >
          <h2>
            {round.title} <span>{round.format}</span>
          </h2>
          <ul className={styles.ties}>
            {round.ties.map((tie) => (
              <li key={tie.id} data-tie={tie.id}>
                <div className={styles.tie}>
                  <Side side={tie.a} />
                  <Side side={tie.b} />
                  {onOpen && tie.a && tie.b && tie.a.score !== null && (
                    <button
                      type="button"
                      className={`text-link ${styles.open}`}
                      aria-label={t.match.openLabel(tie.a.name, tie.b.name)}
                      onClick={() => onOpen(tie.id)}
                    >
                      {t.match.open}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
