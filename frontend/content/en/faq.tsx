export const title = "FAQ";

const QUESTIONS = [
  {
    q: "How is the rating calculated?",
    a: "It uses seven stats, such as kills, gold, damage and vision, weighted differently for each role. The result is compared with other players in the same role, adjusted for the strength of the league and given a small bonus for titles and awards. The stats for each season come from official matches, through Leaguepedia's scoreboards.",
  },
  {
    q: "What does chemistry change?",
    a: "It raises or lowers your team's strength by up to 5%. It counts players from the same country, from the same home region or who have already played together on the same team.",
  },
  {
    q: "Can a team with a lower rating win?",
    a: "Yes. The rating sets each team's chance, and the winner is drawn at random using that chance. Upsets are more common in Bo1, because a single game decides it.",
  },
  {
    q: "What is Challenger mode?",
    a: "It is a draft where cards show no rating and no tier until your team is complete. The strongest cards come up less often, and your opponents at Worlds play stronger.",
  },
  {
    q: "Is FF15 free?",
    a: "Yes. There are no purchases or ads, and the code is public.",
  },
];

export default function Faq() {
  return (
    <>
      {QUESTIONS.map(({ q, a }) => (
        <section key={q}>
          <h2>{q}</h2>
          <p>{a}</p>
        </section>
      ))}
    </>
  );
}
