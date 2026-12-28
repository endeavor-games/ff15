import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { api } from "@/lib/api";
import { playLabel, worldOutcome, worldRounds, worldStatus, worldTeamNames } from "@/lib/bracket";
import { worldMatch } from "@/lib/match";
import type { LiveView } from "@/lib/live";
import type { RoundPlayResult, Run, TeamSeason, Tournament, TournamentMatch } from "@/lib/types";
import { Bracket } from "@/components/Bracket";
import { Button } from "@/components/Button";
import EffectsToggle from "@/components/EffectsToggle";
import { useT } from "@/components/I18n";
import { useEffectsOn } from "@/components/useEffectsOn";
import { GroupTable } from "@/components/GroupTable";
import { LiveMatch } from "@/components/live/LiveMatch";
import { MatchResult } from "@/components/MatchResult";
import { Tabs } from "@/components/Tabs";
import { dealDelay, play as animate } from "@/lib/motion";
import { PlayerCard } from "./PlayerCard";
import { RiftBoard } from "./RiftBoard";
import styles from "./TournamentScreen.module.css";

interface TournamentScreenProps {
  run: Run;
  tournament: Tournament;
  busy: string | number | null;
  /** Joga a próxima rodada e devolve a resposta, sem mostrá-la ainda. */
  onPlay: () => Promise<RoundPlayResult | null>;
  /** Mostra o Mundial depois da rodada. */
  onUpdate: (t: Tournament) => void;
  onNewDraft: () => void;
  onLeave: () => void;
}

export function TournamentScreen({ run, tournament, busy, onPlay, onUpdate, onNewDraft, onLeave }: TournamentScreenProps) {
  const t = useT();
  const state = tournament.state_data;
  const [on] = useEffectsOn();
  const [teamSeasons, setTeamSeasons] = useState<TeamSeason[]>([]);
  const [tab, setTab] = useState("groups");
  const [round, setRound] = useState(state.phase === "GROUPS" ? state.current_round : 3);
  const [opened, setOpened] = useState<TournamentMatch | null>(null);
  // A partida que está passando; a rodada só aparece quando ela termina.
  // A visão é calculada uma vez: um objeto novo a cada render recomeçaria o jogo.
  const [watching, setWatching] = useState<{ match: TournamentMatch; live: LiveView; next?: Tournament } | null>(null);

  useEffect(() => {
    // Sem a lista, os adversários aparecem pela sigla.
    api.listTeamSeasons().then(setTeamSeasons, () => {});
  }, []);

  useEffect(() => {
    if (state.phase !== "GROUPS") setTab("playoffs");
  }, [state.phase]);

  // Cena de campeão: vem antes do resultado da final, que abre quando ela fecha.
  const [champion, setChampion] = useState<TournamentMatch | null>(null);
  const closeChampion = useCallback(() => {
    setOpened(champion);
    setChampion(null);
  }, [champion]);

  const names = worldTeamNames(state.teams, teamSeasons, t);
  const outcome = worldOutcome(state, names, t);
  const label = playLabel(state, t);
  const userId = state.teams.find((team) => team.is_user)?.id;
  const ratings = Object.fromEntries(state.teams.map((team) => [team.id, team.overall]));

  async function play() {
    if (state.phase === "GROUPS") setRound(state.current_round);
    const result = await onPlay();
    if (!result) return;
    const mine = result.last_user_match;
    const live = mine && worldMatch(mine, result.tournament.state_data, names, t).live;
    if (live) {
      setWatching({ match: mine, live, next: result.tournament });
      return;
    }
    show(result.tournament, mine);
  }

  // O resultado espera a tabela e a chave deslizarem; sem efeitos, abre na hora.
  const opening = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(opening.current), []);

  function show(next: Tournament | undefined, match: TournamentMatch | null) {
    if (next) onUpdate(next);
    const s = next?.state_data;
    const won = s?.phase === "COMPLETED" && state.phase !== "COMPLETED" && s.champion_id === s.teams.find((team) => team.is_user)?.id;
    if (on && won) setChampion(match);
    else if (on && next) opening.current = setTimeout(() => setOpened(match), 700);
    else setOpened(match);
  }

  const openedView = opened && worldMatch(opened, state, names, t);

  return (
    <div className={styles.screen}>
      <header className={styles.header}>
        <div className={styles.title}>
          <div role="status">
            <h1 className="text-[28px] font-bold leading-tight text-lol-gold-100 md:text-4xl">{t.worlds.title}</h1>
            <p className={`mt-1.5 ${outcome ? "text-xl text-lol-gold-100" : "text-[17px]"}`}>
              {outcome ?? worldStatus(state, t)}
            </p>
          </div>
          <div className="flex flex-wrap gap-x-6">
            <button type="button" className="text-link mt-1" onClick={onLeave}>
              {t.draft.seeDrafts}
            </button>
            {!watching && <EffectsToggle />}
          </div>
        </div>
        {!watching && (
          <div className={styles.action}>
            <Button onClick={label ? play : onNewDraft} busy={busy !== null} busyLabel={label ? t.common.playing : t.draft.starting}>
              {label ?? t.draft.draftAgain}
            </Button>
          </div>
        )}
      </header>

      {/* A tabela e a chave ficam montadas e escondidas: na volta, animam a rodada nova. */}
      {watching && (
        <LiveMatch
          key={watching.match.id}
          live={watching.live}
          onFinish={() => {
            setWatching(null);
            show(watching.next, watching.match);
          }}
        />
      )}
      <div hidden={!!watching}>
        {outcome && (
          <ul className={styles.cards} aria-label={t.draft.yourPlayers}>
            {run.slots.map(
              ({ role, picked }) =>
                picked && (
                  <li key={role}>
                    <PlayerCard card={picked} />
                  </li>
                ),
            )}
          </ul>
        )}

        <div className="relative">
          {champion && <ChampionScene slots={run.slots} on={on} onClose={closeChampion} />}
          <Tabs
            label={t.worlds.stages}
            tabs={[
              { id: "groups", label: t.worlds.groups },
              { id: "playoffs", label: t.bracket.playoffs },
            ]}
            value={tab}
            onChange={setTab}
          >
            <div className="pt-6">
              {tab === "playoffs" ? (
                <Bracket
                  animate={on}
                  rounds={worldRounds(state, names, t)}
                  onOpen={(id) => setOpened(state.matches.find((m) => m.id === id) ?? null)}
                />
              ) : (
                <>
                  <div className="mb-10 grid gap-x-14 gap-y-8 lg:grid-cols-2">
                    {Object.entries(state.standings).map(([group, rows]) => (
                      <GroupTable
                        key={group}
                        title={t.table.group(group)}
                        animate={on}
                        rows={rows.map((r) => ({
                          id: r.team_id,
                          name: names[r.team_id],
                          rating: ratings[r.team_id],
                          wins: r.wins,
                          losses: r.losses,
                          diff: r.game_diff,
                          isUser: r.is_user,
                        }))}
                      />
                    ))}
                  </div>
                  <Tabs
                    label={t.worlds.rounds}
                    tabs={[1, 2, 3].map((n) => ({ id: String(n), label: t.worlds.round(n) }))}
                    value={String(round)}
                    onChange={(id) => setRound(Number(id))}
                  >
                    <ul className="max-w-[860px]">
                      {state.matches
                        .filter((m) => m.phase === "GROUPS" && m.round_num === round)
                        .map((m) => (
                          <Fixture key={m.id} match={m} names={names} userId={userId} onOpen={setOpened} />
                        ))}
                    </ul>
                  </Tabs>
                </>
              )}
            </div>
          </Tabs>
        </div>
      </div>

      {/* Fora do bloco escondido: um diálogo modal ali deixaria a partida inerte no replay. */}
      {!watching && (
        <MatchDialog open={openedView !== null} onClose={() => setOpened(null)}>
          {openedView && (
            <MatchResult
              match={openedView}
              headingLevel="h2"
              headingId="result-title"
              onReplay={openedView.live ? () => setWatching({ match: opened!, live: openedView.live! }) : undefined}
            />
          )}
        </MatchDialog>
      )}
    </div>
  );
}

function ChampionScene({ slots, on, onClose }: { slots: Run["slots"]; on: boolean; onClose: () => void }) {
  const t = useT();
  const ref = useRef<HTMLDivElement>(null);
  const title = useRef<HTMLParagraphElement>(null);

  // Efeitos desligados com a cena aberta: ela fecha e o resultado abre.
  useEffect(() => {
    if (!on) onClose();
  }, [on, onClose]);

  useEffect(() => {
    // Some sozinha em 2,5 s; clique ou Esc fecham antes.
    const timer = setTimeout(onClose, 2500);
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      // Só a cena fecha: o Esc não chega a mais ninguém.
      e.stopPropagation();
      e.preventDefault();
      onClose();
    };
    window.addEventListener("keydown", onKey, { capture: true });
    return () => {
      clearTimeout(timer);
      window.removeEventListener("keydown", onKey, { capture: true });
    };
  }, [onClose]);

  useEffect(() => {
    animate(title.current, [{ opacity: 0, translate: "0 12px" }, { opacity: 1, translate: "0 0" }], { duration: 400, easing: "ease-out" }, on);
    ref.current?.querySelectorAll<HTMLElement>("[data-spot]").forEach((spot, i) => {
      spot.style.borderColor = "#3fc1e0";
      animate(spot, [{ opacity: 0 }, { opacity: 1 }], { duration: 300, delay: dealDelay(i) }, on);
    });
  }, [on]);

  return (
    <div
      ref={ref}
      role="status"
      onClick={onClose}
      className="absolute inset-0 z-10 flex cursor-pointer flex-col items-center justify-center gap-6 bg-lol-bg/95"
    >
      <p ref={title} className="font-cinzel text-3xl font-bold text-lol-gold-100 md:text-4xl">
        {t.worlds.champion}
      </p>
      <div className="w-[min(360px,80%)]">
        <RiftBoard slots={slots} />
      </div>
    </div>
  );
}

interface FixtureProps {
  match: TournamentMatch;
  names: Record<number, string>;
  userId?: number;
  onOpen: (m: TournamentMatch) => void;
}

function Fixture({ match: m, names, userId, onOpen }: FixtureProps) {
  const t = useT();
  const mine = m.team_a_id === userId || m.team_b_id === userId;
  const name = (id: number) => (
    <span className={m.winner_id === id ? "font-semibold text-lol-gold-100" : ""}>
      {names[id]}
      {m.winner_id === id && <span className="sr-only">{t.match.wonNote}</span>}
    </span>
  );
  return (
    <li
      className={`grid min-h-[56px] grid-cols-[1fr_auto_1fr] items-center gap-x-4 border-b border-lol-gold-500/40 px-3 py-2 text-[17px] sm:grid-cols-[1fr_auto_1fr_100px] sm:gap-x-6 ${
        mine ? "shadow-[inset_2px_0_#3fc1e0]" : ""
      }`}
    >
      {name(m.team_a_id)}
      <span className="whitespace-nowrap tabular-nums text-lol-gold-100">
        {m.played ? t.match.score(m.score_a, m.score_b) : t.match.versus}
      </span>
      {name(m.team_b_id)}
      {m.played && (
        <button
          type="button"
          className="text-link col-span-3 justify-self-start text-base sm:col-span-1 sm:justify-self-end"
          aria-label={t.match.openLabel(names[m.team_a_id], names[m.team_b_id])}
          onClick={() => onOpen(m)}
        >
          {t.match.open}
        </button>
      )}
    </li>
  );
}

function MatchDialog({ open, onClose, children }: { open: boolean; onClose: () => void; children: ReactNode }) {
  const t = useT();
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!open) return ref.current?.close();
    ref.current?.showModal();
    // Começa no título, e não no primeiro jogo da lista.
    ref.current?.focus();
  }, [open]);

  return (
    <dialog
      ref={ref}
      tabIndex={-1}
      aria-labelledby="result-title"
      onCancel={onClose}
      // O evento "close" chega atrasado e não pode fechar um resultado aberto depois.
      onClose={() => !ref.current?.open && onClose()}
      className="m-auto max-h-[calc(100dvh-32px)] w-[min(720px,calc(100vw-24px))] overscroll-contain border border-lol-gold-300 bg-lol-bg p-5 text-[#b9b4a0] outline-none backdrop:bg-black/70 sm:p-8"
    >
      {children}
      <div className="mt-6">
        <Button onClick={onClose}>{t.worlds.continue}</Button>
      </div>
    </dialog>
  );
}
