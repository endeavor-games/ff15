import { useEffect, useRef, useState } from "react";
import type { Card, Role, Run } from "@/lib/types";
import { countryCode, countryName } from "@/lib/flags";
import { ROLE_INFO } from "@/lib/roles";
import { chemistryFacts, rerollText } from "@/lib/roster";
import { displayRating } from "@/lib/tiers";
import { Button } from "@/components/Button";
import EffectsToggle from "@/components/EffectsToggle";
import { useEffectsOn } from "@/components/useEffectsOn";
import { dealDelay, play } from "@/lib/motion";
import { PlayerCard } from "./PlayerCard";
import { RiftBoard } from "./RiftBoard";
import { RoleIcon } from "./RoleIcon";
import styles from "./DraftScreen.module.css";

interface DraftScreenProps {
  run: Run;
  busy: string | number | null;
  onPick: (id: number) => void;
  onReroll: () => void;
  onStartTournament: () => void;
  onNewDraft: () => void;
  onLeave: () => void;
}

export function DraftScreen({
  run,
  busy,
  onPick,
  onReroll,
  onStartTournament,
  onNewDraft,
  onLeave,
}: DraftScreenProps) {
  const [aimed, setAimed] = useState<Role | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const hand = useRef<HTMLUListElement>(null);
  const [on] = useEffectsOn();
  const pickedByKeyboard = useRef(false);

  // A carta escolhida some da tela; sem isto, quem usa o teclado volta ao topo da página.
  useEffect(() => {
    if (busy !== null || !pickedByKeyboard.current) return;
    pickedByKeyboard.current = false;
    const next = root.current?.querySelector<HTMLElement>("[data-hand] button") ?? root.current?.querySelector(".btn");
    (next as HTMLElement | null | undefined)?.focus();
  }, [busy, run]);

  // A mão velha desce e some enquanto a API responde; a mão nova monta outra lista e recomeça a entrada.
  const reroll = () => {
    onReroll();
    void play(hand.current, [{ opacity: 1, translate: "0 0" }, { opacity: 0, translate: "0 24px" }], { duration: 200 }, on);
  };

  // Se a API falhou, a lista velha continua na tela: tira a saída para a mão não ficar apagada.
  useEffect(() => {
    if (busy === null) hand.current?.getAnimations().forEach((a) => a.cancel());
  }, [busy]);

  const picked = run.slots.map((s) => s.picked).filter((c): c is Card => c !== null);
  const complete = picked.length === run.slots.length;

  return (
    <div ref={root} className={styles.screen}>
      <div className={styles.table}>
        <section className={styles.team} aria-label="Seu time">
          <h2>Seu time</h2>
          <ul>
            {run.slots.map(({ role, picked: card }) => (
              <li key={role} className={card ? "" : `${styles.open} ${role === aimed ? styles.aimed : ""}`}>
                <RoleIcon role={role} />
                {card ? (
                  <>
                    <div className="min-w-0">
                      <b>{card.handle}</b>
                      <small>
                        {card.team_name}, {card.season_year}
                      </small>
                    </div>
                    <strong>{displayRating(card.overall)}</strong>
                  </>
                ) : (
                  <div>{ROLE_INFO[role].label}</div>
                )}
              </li>
            ))}
          </ul>
        </section>

        <div className={styles.board}>
          <RiftBoard slots={run.slots} aimedRole={aimed} />
        </div>

        <section className={styles.round}>
          {complete ? (
            <>
              <div role="status">
                <h1>Time completo</h1>
                {run.team && (
                  <dl>
                    <dt>Nota do time</dt>
                    <dd>{displayRating(run.team.overall)}</dd>
                    <dt>Entrosamento</dt>
                    <dd>
                      {displayRating(run.team.chemistry)} <span>de 100</span>
                    </dd>
                  </dl>
                )}
                <ul>
                  {chemistryFacts(picked, (c) => countryName(countryCode(c) ?? c)).map((fact) => (
                    <li key={fact}>{fact}</li>
                  ))}
                </ul>
              </div>
              <Button onClick={onStartTournament} busy={busy !== null} busyLabel={busy === "tournament" ? "Começando…" : undefined}>
                Começar o Mundial
              </Button>
              <div className="mt-4 flex flex-wrap gap-x-6">
                <button type="button" className="text-link" onClick={onNewDraft}>
                  Fazer outro draft
                </button>
                <button type="button" className="text-link" onClick={onLeave}>
                  Ver seus drafts
                </button>
                <EffectsToggle />
              </div>
            </>
          ) : (
            <>
              <div role="status">
                <h1>Rodada {run.round} de 5</h1>
                <p>Fique com uma carta. O jogador entra na posição dele e não sai mais.</p>
              </div>
              <Button
                onClick={reroll}
                disabled={run.rerolls_remaining <= 0}
                busy={busy !== null}
                busyLabel={busy === "reroll" ? "Trocando…" : undefined}
              >
                Trocar cartas
              </Button>
              <small>{rerollText(run.rerolls_remaining)}</small>
              <button type="button" className="text-link" onClick={onLeave}>
                Sair do draft
              </button>
              <EffectsToggle />
            </>
          )}
        </section>
      </div>

      {/* A chave recomeça a faixa do celular na primeira carta a cada mão nova. */}
      <ul
        ref={hand}
        key={`${run.round}-${run.rerolls_remaining}-${complete}`}
        data-hand
        className={styles.hand}
        aria-label={complete ? "Seus jogadores" : "Cartas da rodada"}
        aria-busy={busy !== null}
        onClickCapture={(e) => {
          pickedByKeyboard.current = e.detail === 0;
        }}
      >
        {complete
          ? picked.map((card) => (
              <li key={card.player_season_id}>
                <PlayerCard card={card} />
              </li>
            ))
          : run.hand?.map((card, i) => (
              <li key={card.player_season_id}>
                <PlayerCard
                  card={card}
                  dealt={on ? dealDelay(i) : undefined}
                  disabled={busy !== null}
                  onAim={(on) => setAimed(on ? card.role : null)}
                  onPick={() => {
                    setAimed(null);
                    onPick(card.player_season_id);
                  }}
                />
              </li>
            ))}
      </ul>
    </div>
  );
}
