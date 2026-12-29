import { LocalLink } from "@/components/I18n";

export const title = "About";
export const heading = "About FF15";

export default function About() {
  return (
    <>
      <p>
        FF15 is a game about building League of Legends teams with professional players. It is an independent, free
        project with no ads, made by fans of the competitive scene.
      </p>
      <section>
        <h2>Players and teams</h2>
        <p>
          The players, teams and rosters are real, from the 2023 to 2025 seasons of the LCK, LPL, LEC, LCS and CBLOL.
          The stats for each season come from official matches, through Leaguepedia&apos;s scoreboards (CC BY-SA 3.0).
        </p>
      </section>
      <section>
        <h2>Ratings</h2>
        <p>
          The rating compares a player with others in the same role, takes the strength of the league into account and
          adds a small bonus for titles and awards.
        </p>
      </section>
      <section>
        <h2>Matches</h2>
        <p>
          The simulation takes into account the strength of each role, chemistry and the lead that carries over from
          one part of the game to the next. The favorite has a better chance, but can lose.
        </p>
      </section>
      <p className="!mt-9">
        The full rules are in{" "}
        <LocalLink href="/como-jogar" className="text-link">
          How to play
        </LocalLink>
        .
      </p>
    </>
  );
}
