import type { Round, TieSide } from "@/lib/bracket";
import styles from "./Bracket.module.css";
import { TeamLogo } from "./TeamLogo";

interface BracketProps {
  rounds: Round[];
  /** Com ele, jogos já disputados ganham "Ver partida". */
  onOpen?: (tieId: string) => void;
}

function Side({ side }: { side: TieSide | null }) {
  if (!side) return <div className={styles.side}>A definir</div>;
  return (
    <div className={`${styles.side} ${side.won ? styles.won : ""} ${side.isUser ? styles.user : ""}`}>
      <span>
        <TeamLogo name={side.name} />
        {side.name}
        {side.won && <span className="sr-only">, venceu</span>}
      </span>
      {side.score !== null && <span className="tabular-nums">{side.score}</span>}
    </div>
  );
}

export function Bracket({ rounds, onOpen }: BracketProps) {
  return (
    <div className={styles.bracket}>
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
              <li key={tie.id}>
                <div className={styles.tie}>
                  <Side side={tie.a} />
                  <Side side={tie.b} />
                  {onOpen && tie.a && tie.b && tie.a.score !== null && (
                    <button
                      type="button"
                      className={`text-link ${styles.open}`}
                      aria-label={`Ver partida, ${tie.a.name} contra ${tie.b.name}`}
                      onClick={() => onOpen(tie.id)}
                    >
                      Ver partida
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
