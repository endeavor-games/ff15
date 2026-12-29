import { useState } from "react";
import type { RunDifficulty, RunSummary } from "@/lib/types";
import { runStatusLabel } from "@/lib/roster";
import { Button } from "@/components/Button";
import { useT } from "@/components/I18n";

interface RunLobbyProps {
  runs: RunSummary[];
  /** Id do draft que está abrindo, "start" ao começar um novo. */
  busy: string | number | null;
  onStart: (difficulty: RunDifficulty) => void;
  onOpen: (id: number) => void;
}

export function RunLobby({ runs, busy, onStart, onOpen }: RunLobbyProps) {
  const t = useT();
  const [difficulty, setDifficulty] = useState<RunDifficulty>("normal");
  const difficulties: { id: RunDifficulty; label: string; text: string }[] = [
    { id: "normal", label: t.lobby.normal, text: t.lobby.normalText },
    { id: "challenger", label: t.lobby.challenger, text: t.lobby.challengerText },
  ];
  const when = (iso: string) =>
    new Date(iso).toLocaleString(t.locale, { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

  return (
    <div className="max-w-[760px]">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          onStart(difficulty);
        }}
      >
        <h1 className="text-[28px] font-bold leading-tight text-lol-gold-100 md:text-4xl">{t.lobby.title}</h1>
        <p className="mt-3 text-[17px]">{t.lobby.intro}</p>
        <fieldset className="mt-5">
          <legend className="sr-only">{t.lobby.difficulty}</legend>
          {difficulties.map(({ id, label, text }) => (
            <label key={id} className="flex cursor-pointer gap-4 border-t border-lol-gold-500/40 py-3.5">
              <input
                type="radio"
                name="difficulty"
                value={id}
                checked={difficulty === id}
                onChange={() => setDifficulty(id)}
                className="mt-1 h-[18px] w-[18px] shrink-0 accent-lol-gold-300 [color-scheme:dark]"
              />
              <span className="grid text-[17px] sm:grid-cols-[130px_1fr]">
                <span className="font-semibold text-lol-gold-100">{label}</span>
                <span>{text}</span>
              </span>
            </label>
          ))}
        </fieldset>
        <div className="mt-4">
          <Button type="submit" busy={busy !== null} busyLabel={busy === "start" ? t.draft.starting : undefined}>
            {t.home.start}
          </Button>
        </div>
      </form>

      <h2 className="mt-14 text-xl font-bold text-lol-gold-100">{t.lobby.drafts}</h2>
      {runs.length === 0 ? (
        <p className="mt-2">{t.lobby.empty}</p>
      ) : (
        <ul className="mt-3">
          {runs.map((r) => (
            <li
              key={r.id}
              className="grid min-h-[60px] grid-cols-[1fr_auto] items-center gap-x-6 border-t border-lol-gold-500/40 py-2.5 sm:grid-cols-[120px_110px_1fr_auto]"
            >
              <span>{when(r.created_at)}</span>
              <span className="col-start-1 sm:col-start-auto">
                {r.difficulty === "challenger" ? t.lobby.challenger : t.lobby.normal}
              </span>
              <span className="col-start-1 text-lol-gold-100 sm:col-start-auto">{runStatusLabel(r.status, t)}</span>
              {/* Draft encerrado antes do fim não tem o que mostrar. */}
              {r.status !== "ABANDONED" && (
                <button
                  type="button"
                  className="text-link col-start-2 row-span-3 row-start-1 sm:col-start-4 sm:row-span-1"
                  aria-label={t.lobby.openLabel(when(r.created_at))}
                  aria-disabled={busy !== null || undefined}
                  onClick={() => onOpen(r.id)}
                >
                  {busy === r.id ? t.lobby.opening : t.lobby.open}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
