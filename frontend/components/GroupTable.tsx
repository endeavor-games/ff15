import { displayRating } from "@/lib/tiers";
import { TeamLogo } from "./TeamLogo";

export interface GroupRow {
  id: number;
  name: string;
  rating?: number;
  wins: number;
  losses: number;
  diff: number;
  isUser?: boolean;
}

const cell = "w-px py-2.5 pl-4 text-right tabular-nums sm:pl-6";

/** As linhas já vêm na ordem da classificação. */
export function GroupTable({ title, rows }: { title: string; rows: GroupRow[] }) {
  const rated = rows.some((r) => r.rating !== undefined);
  return (
    <table className="w-full text-left text-[17px]">
      <caption className="pb-1 text-left font-cinzel text-xl font-bold text-lol-gold-100">{title}</caption>
      <thead className="text-sm">
        <tr>
          <th scope="col" className="py-1.5 pl-3 font-normal">
            Time
          </th>
          {rated && (
            <th scope="col" className={`${cell} font-normal`}>
              Nota
            </th>
          )}
          <th scope="col" className={`${cell} font-normal`}>
            <abbr title="Vitórias" className="no-underline">
              V
            </abbr>
          </th>
          <th scope="col" className={`${cell} font-normal`}>
            <abbr title="Derrotas" className="no-underline">
              D
            </abbr>
          </th>
          <th scope="col" className={`${cell} font-normal`}>
            Saldo
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr
            key={r.id}
            className={`border-t border-lol-gold-500/40 ${r.isUser ? "text-lol-gold-100 shadow-[inset_2px_0_#c8aa6e]" : ""}`}
          >
            <th scope="row" className={`py-2.5 pl-3 ${r.isUser ? "font-semibold" : "font-normal"}`}>
              <span className="mr-3 tabular-nums">{i + 1}</span>
              <TeamLogo name={r.name} />
              {r.name}
            </th>
            {rated && <td className={cell}>{displayRating(r.rating)}</td>}
            <td className={cell}>{r.wins}</td>
            <td className={cell}>{r.losses}</td>
            <td className={cell}>{r.diff > 0 ? `+${r.diff}` : r.diff}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
