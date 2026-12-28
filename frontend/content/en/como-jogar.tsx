import { LocalLink } from "@/components/I18n";
import { TierList } from "@/components/TierList";

export const title = "How to play";

export default function HowToPlay() {
  return (
    <>
      <section id="draft">
        <h2>Draft</h2>
        <p>
          The draft has five rounds. In each one you get five cards and pick one, which fills its role on your team:
          Top, Jungle, Mid, Bot or Support.
        </p>
        <p>
          If you don&apos;t like any of the cards, reroll the whole hand. You get three rerolls for the entire draft,
          and the ones you don&apos;t use in a round carry over to the next.
        </p>
      </section>
      <section id="desafiante">
        <h2>Challenger mode</h2>
        <p>
          Cards show no rating and no tier until your team is complete: you pick by name, team and season. The
          strongest cards also come up less often, and your opponents at Worlds play stronger.
        </p>
      </section>
      <section id="entrosamento">
        <h2>Chemistry</h2>
        <p>
          Players from the same country or the same home region, or who have already played together on the same team,
          understand each other better. Chemistry raises or lowers your team&apos;s strength a little in every match.
        </p>
      </section>
      <section id="mundial">
        <h2>Worlds</h2>
        <p>
          There are eight teams, yours and seven real ones, in two groups of four. In the group stage everyone in a
          group plays each other in single games (Bo1). All eight advance: where you finish in the group decides who
          you face in the quarterfinals.
        </p>
        <p>The quarterfinals and semifinals are best of three (Bo3). The final is best of five (Bo5).</p>
        <p>Each of your matches plays live, game by game. You can watch to the end or skip straight to the result.</p>
      </section>
      <section id="elos">
        <h2>Ratings and tiers</h2>
        <p>Ratings go from 0 to 100. The border of a card shows its tier.</p>
        <TierList />
      </section>
      <p className="!mt-12">
        <LocalLink href="/manager" className="btn inline-block">
          Start draft
        </LocalLink>
      </p>
    </>
  );
}
