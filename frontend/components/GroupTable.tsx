"use client";

import { useLayoutEffect, useRef } from "react";
import { play, shifts } from "@/lib/motion";
import { displayRating } from "@/lib/tiers";
import { useT } from "./I18n";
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
export function GroupTable({ title, rows, animate = false }: { title: string; rows: GroupRow[]; animate?: boolean }) {
  const t = useT();
  const rated = rows.some((r) => r.rating !== undefined);
  const body = useRef<HTMLTableSectionElement>(null);
  // Ordem e textos da montagem anterior, por nome do time.
  const before = useRef<{ order: string[]; cells: Record<string, string[]> } | null>(null);

  useLayoutEffect(() => {
    const trs = Array.from(body.current?.rows ?? []);
    const order = rows.map((r) => r.name);
    const cells = Object.fromEntries(trs.map((tr, i) => [order[i], Array.from(tr.cells, (c) => c.textContent ?? "")]));
    const prev = before.current;
    before.current = { order, cells };
    if (!animate || !prev) return;
    const moved = shifts(prev.order, order);
    trs.forEach((tr, i) => {
      const n = moved[order[i]];
      if (n) void play(tr, [{ translate: `0 ${-n * tr.getBoundingClientRect().height}px` }], { duration: 400, fill: "backwards" }, true);
      // Placar que mudou: começa claro e volta à cor do texto.
      Array.from(tr.cells).forEach((c, j) => {
        if (j > 0 && prev.cells[order[i]] && prev.cells[order[i]][j] !== cells[order[i]][j])
          void play(c, [{ color: "#f0e6d2" }], { duration: 600, fill: "backwards" }, true);
      });
    });
  });
  return (
    <table className="w-full text-left text-[17px]">
      <caption className="pb-1 text-left font-cinzel text-xl font-bold text-lol-gold-100">{title}</caption>
      <thead className="text-sm">
        <tr>
          <th scope="col" className="py-1.5 pl-3 font-normal">
            {t.table.team}
          </th>
          {rated && (
            <th scope="col" className={`${cell} font-normal`}>
              {t.table.rating}
            </th>
          )}
          <th scope="col" className={`${cell} font-normal`}>
            <abbr title={t.table.winsTitle} className="no-underline">
              {t.table.wins}
            </abbr>
          </th>
          <th scope="col" className={`${cell} font-normal`}>
            <abbr title={t.table.lossesTitle} className="no-underline">
              {t.table.losses}
            </abbr>
          </th>
          <th scope="col" className={`${cell} font-normal`}>
            {t.table.diff}
          </th>
        </tr>
      </thead>
      <tbody ref={body}>
        {rows.map((r, i) => (
          <tr
            key={r.id}
            className={`border-t border-lol-gold-500/40 ${r.isUser ? "text-lol-gold-100 shadow-[inset_2px_0_#3fc1e0]" : ""}`}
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
