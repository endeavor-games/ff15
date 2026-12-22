import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Card, Role, Run } from "@/lib/types";
import { countryCode, countryName } from "@/lib/flags";
import { ROLE_INFO } from "@/lib/roles";
import { chemistryFacts, rerollText } from "@/lib/roster";
import { displayRating } from "@/lib/tiers";
import { Button } from "@/components/Button";
import EffectsToggle from "@/components/EffectsToggle";
import { useEffectsOn } from "@/components/useEffectsOn";
import { countUp, dealDelay, play } from "@/lib/motion";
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

const BLUE = "#3fc1e0";
const GOLD = "#c8aa6e";
const FLY = 450;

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
  const flying = useRef<{ clone: HTMLElement; anim: Animation | null; count: number } | null>(null);
  const prevRoles = useRef<Set<Role> | null>(null);
  const wasComplete = useRef<boolean | null>(null);
  const raf = useRef(0);
  const [elapsed, setElapsed] = useState<number | null>(null);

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

  const picked = run.slots.map((s) => s.picked).filter((c): c is Card => c !== null);
  const complete = picked.length === run.slots.length;

  // Clone só visual da carta escolhida voa até a posição; a mão inteira some, a escolhida também.
  const fly = (li: HTMLElement | null, role: Role) => {
    const card = li?.firstElementChild;
    if (!on || !li || !(card instanceof HTMLElement)) return;
    hand.current?.querySelectorAll("li").forEach((other) => {
      void play(other, [{ opacity: 1, translate: "0 0" }, { opacity: 0, translate: "0 24px" }], { duration: 200 }, on);
    });
    const from = card.getBoundingClientRect();
    const spot = root.current?.querySelector<HTMLElement>(`[data-spot="${role}"]`);
    // Mapa abaixo da dobra (celular): o destino é a linha da posição em "Seu time".
    const dest = spot && spot.getBoundingClientRect().top <= innerHeight ? spot : root.current?.querySelector<HTMLElement>(`[data-row="${role}"]`);
    if (!dest) return;
    const to = dest.getBoundingClientRect();
    const clone = card.cloneNode(true) as HTMLElement;
    clone.setAttribute("aria-hidden", "true");
    // A cópia mostra a frente parada: sem verso e sem a virada da entrada.
    clone.querySelector("[data-back]")?.remove();
    [clone, ...clone.querySelectorAll<HTMLElement>("*")].forEach((el) => (el.style.animation = "none"));
    Object.assign(clone.style, {
      position: "fixed", margin: "0", zIndex: "50", pointerEvents: "none", transformOrigin: "center",
      left: `${from.left}px`, top: `${from.top}px`, width: `${from.width}px`, height: `${from.height}px`,
    });
    document.body.appendChild(clone);
    const anim = clone.animate(
      [
        { transform: "none", opacity: 1 },
        {
          transform: `translate(${to.left + to.width / 2 - from.left - from.width / 2}px, ${to.top + to.height / 2 - from.top - from.height / 2}px) scale(${72 / from.width})`,
          opacity: 0.9,
        },
      ],
      { duration: FLY, easing: "ease-in", fill: "both" },
    );
    const entry = { clone, anim, count: picked.length };
    flying.current = entry;
    const end = () => {
      clone.remove();
      if (flying.current === entry) flying.current = null;
    };
    anim.finished.then(end, end);
  };

  // Se a API falhou, a lista velha continua na tela: tira as saídas e o clone para a mão ficar inteira.
  useEffect(() => {
    if (busy !== null) return;
    hand.current?.getAnimations().forEach((a) => a.cancel());
    // Sempre: o fill da saída não pode sobreviver a um li reaproveitado pela mão nova.
    hand.current?.querySelectorAll("li").forEach((li) => li.getAnimations().forEach((a) => a.cancel()));
    const f = flying.current;
    if (f && f.count === picked.length) f.anim?.cancel();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só reage ao fim do pedido
  }, [busy]);

  // Posição que acabou de ser preenchida: o ponto cresce e a linha acende em azul.
  useEffect(() => {
    const now = new Set(run.slots.filter((s) => s.picked).map((s) => s.role));
    const before = prevRoles.current;
    prevRoles.current = now;
    if (!before) return;
    now.forEach((role) => {
      if (before.has(role)) return;
      const delay = flying.current ? FLY - 150 : 0;
      void play(root.current?.querySelector(`[data-spot="${role}"]`) ?? null, [{ scale: 0.6 }, { scale: 1 }], { duration: 300, delay, fill: "backwards" }, on);
      void play(root.current?.querySelector(`[data-row="${role}"]`) ?? null, [{ backgroundColor: `${BLUE}33` }, { backgroundColor: `${BLUE}00` }], { duration: 600, delay, fill: "backwards" }, on);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `on` só vale na hora da troca
  }, [run.slots]);

  // Time completo nesta tela: as posições acendem uma após a outra e as notas contam.
  useLayoutEffect(() => {
    const before = wasComplete.current;
    wasComplete.current = complete;
    if (before !== false || !complete || !on) return;
    run.slots.forEach(({ role }, i) => {
      const spot = root.current?.querySelector(`[data-spot="${role}"]`) ?? null;
      void play(spot, [{ borderColor: GOLD }, { borderColor: BLUE }, { borderColor: GOLD }], { duration: 300, delay: 300 + dealDelay(i), fill: "backwards" }, on);
    });
    const start = performance.now() + 300;
    setElapsed(0);
    const tick = (now: number) => {
      const t = Math.min(600, Math.max(0, now - start));
      setElapsed(t >= 600 ? null : t);
      if (t < 600) raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- roda só quando `complete` muda
  }, [complete]);

  // Efeitos desligados no meio da contagem: mostra a nota final na hora.
  useEffect(() => {
    if (on) return;
    cancelAnimationFrame(raf.current);
    flying.current?.anim?.cancel();
    setElapsed(null);
  }, [on]);

  useEffect(() => () => {
    cancelAnimationFrame(raf.current);
    flying.current?.anim?.cancel();
  }, []);

  // Durante a contagem, mostra o número parcial; às cegas (sem nota) continua "?".
  // O número que conta fica escondido do leitor de tela; ele lê só a nota final.
  const rating = (v: number | null | undefined) =>
    elapsed === null || v == null ? (
      displayRating(v)
    ) : (
      <>
        <span aria-hidden="true">{countUp(v, elapsed)}</span>
        <span className="sr-only">{displayRating(v)}</span>
      </>
    );

  return (
    <div ref={root} className={styles.screen}>
      <div className={styles.table}>
        <section className={styles.team} aria-label="Seu time">
          <h2>Seu time</h2>
          <ul>
            {run.slots.map(({ role, picked: card }) => (
              <li key={role} data-row={role} className={card ? "" : `${styles.open} ${role === aimed ? styles.aimed : ""}`}>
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
                    <dd>{rating(run.team.overall)}</dd>
                    <dt>Entrosamento</dt>
                    <dd>
                      {rating(run.team.chemistry)} <span>de 100</span>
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
              <div className="flex flex-wrap gap-x-6">
                <button type="button" className="text-link" onClick={onLeave}>
                  Sair do draft
                </button>
                <EffectsToggle />
              </div>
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
              <li key={card.player_season_id} data-card={card.player_season_id}>
                <PlayerCard
                  card={card}
                  dealt={on ? dealDelay(i) : undefined}
                  disabled={busy !== null}
                  onAim={(on) => setAimed(on ? card.role : null)}
                  onPick={() => {
                    setAimed(null);
                    onPick(card.player_season_id);
                    fly(hand.current?.querySelector<HTMLElement>(`[data-card="${card.player_season_id}"]`) ?? null, card.role);
                  }}
                />
              </li>
            ))}
      </ul>
    </div>
  );
}
