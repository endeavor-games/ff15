"use client";

import { Suspense, useCallback, useEffect, useRef, useState, type Ref } from "react";
import { useSearchParams } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { teamLabel } from "@/lib/bracket";
import { quickMatch, type MatchView } from "@/lib/match";
import type { MatchFormat, TeamSeason } from "@/lib/types";
import { Button } from "@/components/Button";
import { useT } from "@/components/I18n";
import { MatchResult } from "@/components/MatchResult";
import { LiveMatch } from "@/components/live/LiveMatch";
import { Notice } from "@/components/Notice";

const FORMATS: MatchFormat[] = ["BO1", "BO3", "BO5"];

export default function SimulationPage() {
  return (
    <div className="landscape flex-1">
      <div className="mx-auto w-full max-w-[1280px] px-[18px] pb-10 pt-[22px] md:px-12">
        {/* A partida ao vivo usa a largura toda. */}
        <div className="max-w-[760px] has-[[data-live]]:max-w-none">
          <Suspense fallback={<Skeleton />}>
            <QuickMatch />
          </Suspense>
        </div>
      </div>
    </div>
  );
}

function QuickMatch() {
  const t = useT();
  const params = useSearchParams();
  const [teams, setTeams] = useState<Map<string, number> | null>(null);
  const [nameA, setNameA] = useState("");
  const [nameB, setNameB] = useState("");
  const [format, setFormat] = useState<MatchFormat>("BO3");
  const [result, setResult] = useState<{ id: number; view: MatchView } | null>(null);
  // Partida com lances abre ao vivo; o resumo só aparece depois.
  const [watching, setWatching] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // O estado só muda no próximo desenho; a ref barra o segundo clique já neste.
  const playing = useRef(false);
  const resultRef = useRef<HTMLDivElement>(null);
  const firstField = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const all: TeamSeason[] = await api.listTeamSeasons();
      const labels = new Map(all.map((ts) => [ts.id, teamLabel(ts, all)]));
      setTeams(new Map([...labels].map(([id, label]) => [label, id])));
      // Um link pode trazer os times já escolhidos; id desconhecido deixa o campo vazio.
      setNameA(labels.get(Number(params.get("teamA"))) ?? "");
      setNameB(labels.get(Number(params.get("teamB"))) ?? "");
    } catch {
      setError(t.quick.loadFailed);
    }
  }, [params, t]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (result && !watching) resultRef.current?.focus();
  }, [result, watching]);

  const a = teams?.get(nameA);
  const b = teams?.get(nameB);
  const missing =
    a === undefined || b === undefined ? t.quick.pickBoth : a === b ? t.quick.pickDifferent : null;

  async function play() {
    if (a === undefined || b === undefined || missing || playing.current) return;
    playing.current = true;
    setBusy(true);
    setError(null);
    try {
      const match = await api.simulateMatch({ team_season_a_id: a, team_season_b_id: b, match_format: format });
      const view = quickMatch(match, { id: a, name: nameA }, { id: b, name: nameB }, t);
      setResult({ id: match.match_id, view });
      setWatching(view.live !== null);
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 422
          ? t.quick.noStarters
          : t.quick.playFailed,
      );
    } finally {
      playing.current = false;
      setBusy(false);
    }
  }

  function changeTeams() {
    setResult(null);
    setError(null);
    // O campo só existe depois que o formulário volta.
    requestAnimationFrame(() => firstField.current?.focus());
  }

  if (!teams) {
    return error ? (
      <>
        <Title />
        <div className="mt-5">
          <Notice message={error} onRetry={load} />
        </div>
      </>
    ) : (
      <Skeleton />
    );
  }

  if (result && watching && result.view.live) {
    return (
      <div data-live className="grid gap-7">
        <Title />
        <LiveMatch key={result.id} live={result.view.live} onFinish={() => setWatching(false)} />
      </div>
    );
  }

  if (result) {
    return (
      <>
        {error && <Notice message={error} onClose={() => setError(null)} />}
        <div ref={resultRef} tabIndex={-1} aria-labelledby="result-title" role="region" className="outline-none">
          <MatchResult
            key={result.id}
            match={result.view}
            headingLevel="h1"
            headingId="result-title"
            onReplay={result.view.live ? () => setWatching(true) : undefined}
          />
        </div>
        <div className="mt-7 flex flex-wrap items-center gap-x-7 gap-y-3">
          <Button onClick={play} busy={busy} busyLabel={t.common.playing}>
            {t.quick.playAgain}
          </Button>
          <button type="button" className="text-link" onClick={changeTeams} disabled={busy}>
            {t.quick.changeTeams}
          </button>
        </div>
      </>
    );
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        play();
      }}
    >
      {error && <Notice message={error} onClose={() => setError(null)} />}
      <Title />
      <p className="mt-3 text-[17px]">{t.quick.intro}</p>
      <div className="mt-6 grid gap-x-8 gap-y-5 sm:grid-cols-2">
        <TeamField ref={firstField} label={t.quick.firstTeam} value={nameA} onChange={setNameA} />
        <TeamField label={t.quick.secondTeam} value={nameB} onChange={setNameB} />
      </div>
      <datalist id="teams">
        {[...teams.keys()].map((label) => (
          <option key={label} value={label} />
        ))}
      </datalist>
      <fieldset className="mt-6">
        <legend className="font-semibold text-lol-gold-100">{t.quick.format}</legend>
        <div className="mt-1 flex gap-8">
          {FORMATS.map((id) => (
            <label key={id} className="flex cursor-pointer items-center gap-2.5 py-2.5 text-[17px]">
              <input
                type="radio"
                name="format"
                checked={format === id}
                onChange={() => setFormat(id)}
                className="h-[18px] w-[18px] accent-lol-gold-300 [color-scheme:dark]"
              />
              {t.formats[id]}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3">
        <Button type="submit" disabled={missing !== null} aria-describedby="missing" busy={busy} busyLabel={t.common.playing}>
          {t.quick.play}
        </Button>
        <p id="missing">{missing}</p>
      </div>
    </form>
  );
}

function Title() {
  const t = useT();
  return <h1 className="text-[28px] font-bold leading-tight text-lol-gold-100 md:text-4xl">{t.nav.quick}</h1>;
}

interface TeamFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  ref?: Ref<HTMLInputElement>;
}

function TeamField({ label, value, onChange, ref }: TeamFieldProps) {
  return (
    <label className="block">
      <span className="font-semibold text-lol-gold-100">{label}</span>
      <input
        ref={ref}
        list="teams"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="T1, LCK 2024"
        autoComplete="off"
        spellCheck={false}
        className="mt-1.5 w-full border border-lol-gold-500 bg-lol-bg px-3.5 py-3 text-[17px] text-lol-gold-100 [color-scheme:dark] placeholder:text-[#8f8b7c]"
      />
    </label>
  );
}

function Skeleton() {
  const t = useT();
  return (
    <div aria-busy="true">
      <p role="status" className="sr-only">
        {t.common.loading}
      </p>
      <div className="h-10 w-64 bg-[#0e1a2d]" />
      <div className="mt-6 h-20 bg-[#0e1a2d]" />
      <div className="mt-6 h-14 w-52 bg-[#0e1a2d]" />
    </div>
  );
}
