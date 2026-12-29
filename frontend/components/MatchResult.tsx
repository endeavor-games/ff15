import type { GameView, MatchView, SideView } from "@/lib/match";
import { useT } from "./I18n";
import { TeamLogo } from "./TeamLogo";

interface MatchResultProps {
  match: MatchView;
  headingLevel: "h1" | "h2";
  headingId?: string;
  /** Mostra o botão de rever a partida abaixo do placar. */
  onReplay?: () => void;
}

function Acts({ game }: { game: GameView }) {
  return (
    <dl className="grid gap-x-5 gap-y-1 pb-4 sm:grid-cols-[96px_1fr] sm:gap-y-2.5">
      {game.acts.map((act) => (
        <div key={act.title} className="contents">
          <dt className="font-semibold text-lol-gold-100">{act.title}</dt>
          <dd className="mb-2 sm:mb-0">{act.text}</dd>
        </div>
      ))}
    </dl>
  );
}

function Side({ side, other }: { side: SideView; other: SideView }) {
  return (
    <div className={side.score > other.score ? "text-lol-gold-100" : ""}>
      <p className="font-cinzel text-lg font-bold leading-tight sm:text-xl">
        <TeamLogo name={side.name} />
        {side.name}
      </p>
      <p className="mt-1 text-[15px] text-[#b9b4a0]">{side.details}</p>
    </div>
  );
}

export function MatchResult({ match, headingLevel: Heading, headingId, onReplay }: MatchResultProps) {
  const t = useT();
  const { title, a, b, games, log } = match;
  const summary = (g: GameView) => t.match.summary(g.winner, g.minutes, ...g.kills);
  return (
    <div className="text-[17px]">
      <Heading id={headingId} className="text-3xl font-bold text-lol-gold-100">
        {title}
      </Heading>
      <div className="mt-4 grid grid-cols-[1fr_auto_1fr] items-start gap-4 sm:gap-8">
        <Side side={a} other={b} />
        <p className="whitespace-nowrap font-cinzel text-2xl font-bold text-lol-gold-100 sm:text-3xl">
          {t.match.score(a.score, b.score)}
        </p>
        <div className="text-right">
          <Side side={b} other={a} />
        </div>
      </div>
      {onReplay && (
        <button type="button" className="text-link mt-3" onClick={onReplay}>
          {t.match.replay}
        </button>
      )}

      <div className="mt-6 border-t border-lol-gold-500/50">
        {games.length === 1 ? (
          <>
            <p className="py-3 text-lol-gold-100">{summary(games[0])}</p>
            <Acts game={games[0]} />
          </>
        ) : (
          games.map((g, i) => (
            <details key={g.number} open={i === 0} className="border-b border-lol-gold-500/40">
              <summary className="cursor-pointer py-3 text-lol-gold-100 marker:text-lol-gold-300">
                <span className="ml-1 font-semibold">{t.match.game(g.number)}</span> {summary(g)}
              </summary>
              <Acts game={g} />
            </details>
          ))
        )}
        {games.length === 0 && (
          <div className="grid gap-1.5 py-3">
            {log.map((line, i) => (
              <p key={i}>{line}</p>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
