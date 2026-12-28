"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { RoundPlayResult, Run, RunDifficulty, RunSummary, Tournament } from "@/lib/types";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { Notice } from "@/components/Notice";
import { DraftScreen } from "@/components/manager/DraftScreen";
import { RunLobby } from "@/components/manager/RunLobby";
import { TournamentScreen } from "@/components/manager/TournamentScreen";

const IN_PROGRESS = ["DRAFTING", "TOURNAMENT_GROUPS", "TOURNAMENT_PLAYOFFS"];
const WITH_TOURNAMENT = ["TOURNAMENT_GROUPS", "TOURNAMENT_PLAYOFFS", "COMPLETED"];

const statusOf = (err: unknown) => (err instanceof ApiError ? err.status : null);

export default function ManagerPage() {
  const [load, setLoad] = useState<"loading" | "failed" | "ready">("loading");
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [run, setRun] = useState<Run | null>(null);
  const [tournament, setTournament] = useState<Tournament | null>(null);
  const [busy, setBusy] = useState<string | number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState<RunDifficulty | null>(null);
  // Barra o segundo clique antes de o React redesenhar.
  const acting = useRef(false);

  const open = useCallback(async (id: number) => {
    const next = await api.getRun(id);
    const world = WITH_TOURNAMENT.includes(next.status) ? await api.getTournament(id) : null;
    setRun(next);
    setTournament(world);
  }, []);

  const loadAll = useCallback(async () => {
    setLoad("loading");
    try {
      const list = await api.listRuns();
      setRuns(list);
      const current = list.find((r) => IN_PROGRESS.includes(r.status));
      if (current) await open(current.id);
      setLoad("ready");
    } catch {
      setLoad("failed");
    }
  }, [open]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const refreshRuns = () => api.listRuns().then(setRuns, () => {});

  function leave() {
    if (acting.current) return;
    setRun(null);
    setTournament(null);
    setError(null);
    refreshRuns();
  }

  async function act(name: string | number, failure: string, action: () => Promise<void>) {
    if (acting.current) return;
    acting.current = true;
    setBusy(name);
    setError(null);
    try {
      await action();
    } catch (err) {
      const status = statusOf(err);
      if (status === 404) {
        setRun(null);
        setTournament(null);
        setError("Este draft não existe mais. Comece outro ou abra um da lista.");
        refreshRuns();
      } else if (run && (status === 409 || status === 422)) {
        // O servidor já está em outro ponto, por exemplo por uma segunda aba.
        const synced = await open(run.id).then(() => true, () => false);
        setError(synced ? "Isso já tinha mudado em outra aba. A tela foi atualizada." : failure);
      } else {
        setError(failure);
      }
    } finally {
      acting.current = false;
      setBusy(null);
    }
  }

  const start = (difficulty: RunDifficulty) =>
    act("start", "Não foi possível começar o draft. Tente de novo.", async () => {
      setRun(await api.startRun({ difficulty }));
      setTournament(null);
      refreshRuns();
    });

  // A API encerra o draft aberto quando outro começa.
  function askToStart(difficulty: RunDifficulty) {
    if (runs.some((r) => r.status === "DRAFTING" && r.id !== run?.id)) setConfirming(difficulty);
    else start(difficulty);
  }

  const pick = (cardId: number) =>
    act("pick", "Não foi possível escolher a carta. Tente de novo.", async () => {
      const next = await api.pickCard(run!.id, cardId);
      setRun(next);
      if (next.status !== "DRAFTING") refreshRuns();
    });

  const reroll = () =>
    act("reroll", "Não foi possível trocar as cartas. Tente de novo.", async () => {
      setRun(await api.rerollHand(run!.id));
    });

  const startTournament = () =>
    act("tournament", "Não foi possível começar o Mundial. Tente de novo.", async () => {
      setTournament(await api.startTournament(run!.id));
      setRun({ ...run!, status: "TOURNAMENT_GROUPS" });
      refreshRuns();
    });

  // A tela mostra a rodada nova só depois da partida, para não revelar o resultado.
  async function playRound() {
    let played: RoundPlayResult | null = null;
    await act("round", "Não foi possível jogar a rodada. Tente de novo.", async () => {
      played = await api.playTournamentRound(run!.id);
    });
    return played;
  }

  return (
    <div className="landscape flex-1">
      <div className="mx-auto w-full max-w-[1280px] px-[18px] pb-10 pt-[22px] md:px-12">
        {error && <Notice message={error} onClose={() => setError(null)} />}
        {load === "loading" ? (
          <ManagerSkeleton />
        ) : load === "failed" ? (
          <>
            <h1 className="mb-5 text-4xl font-bold text-lol-gold-100">Manager</h1>
            <Notice message="Não foi possível carregar seus drafts. Confira sua conexão." onRetry={loadAll} />
          </>
        ) : !run ? (
          <RunLobby
            runs={runs}
            busy={busy}
            onStart={askToStart}
            onOpen={(id) => act(id, "Não foi possível abrir o draft. Tente de novo.", () => open(id))}
          />
        ) : tournament ? (
          <TournamentScreen
            key={run.id}
            run={run}
            tournament={tournament}
            busy={busy}
            onPlay={playRound}
            onUpdate={setTournament}
            onNewDraft={() => askToStart(run.difficulty ?? "normal")}
            onLeave={leave}
          />
        ) : (
          <DraftScreen
            run={run}
            busy={busy}
            onPick={pick}
            onReroll={reroll}
            onStartTournament={startTournament}
            onNewDraft={() => askToStart(run.difficulty ?? "normal")}
            onLeave={leave}
          />
        )}
      </div>
      <ConfirmDialog
        open={confirming !== null}
        title="Começar outro draft"
        text="Isso encerra o draft em andamento."
        confirmLabel="Começar outro"
        onCancel={() => setConfirming(null)}
        onConfirm={() => {
          setConfirming(null);
          if (confirming) start(confirming);
        }}
      />
    </div>
  );
}

function ManagerSkeleton() {
  return (
    <div aria-busy="true">
      <p role="status" className="sr-only">
        Carregando
      </p>
      <div className="h-10 w-56 bg-[#0e1a2d]" />
      <div className="mt-6 h-40 max-w-[760px] bg-[#0e1a2d]" />
      <div className="mt-14 h-40 max-w-[760px] bg-[#0e1a2d]" />
    </div>
  );
}
