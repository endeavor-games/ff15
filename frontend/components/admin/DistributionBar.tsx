"use client";

import { RarityConfig } from "@/lib/api";

interface DistributionBarProps {
  weights: RarityConfig;
}

export function DistributionBar({ weights }: DistributionBarProps) {
  const total =
    weights.weight_horrivel +
    weights.weight_ruim +
    weights.weight_mediano +
    weights.weight_bom +
    weights.weight_muito_bom +
    weights.weight_lendario;

  const safeTotal = total > 0 ? total : 1;

  const segments = [
    { label: "Horrível", val: weights.weight_horrivel, color: "#6b7280" },
    { label: "Ruim", val: weights.weight_ruim, color: "#cd7f32" },
    { label: "Mediano", val: weights.weight_mediano, color: "#10b981" },
    { label: "Bom", val: weights.weight_bom, color: "#a855f7" },
    { label: "Muito Bom", val: weights.weight_muito_bom, color: "#ef4444" },
    { label: "Lendário", val: weights.weight_lendario, color: "#eab308" },
  ].map((s) => ({
    ...s,
    pct: ((s.val / safeTotal) * 100).toFixed(1),
    pctNum: (s.val / safeTotal) * 100,
  }));

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center text-xs text-lol-stone-300">
        <span>Distribuição de Probabilidade por Mão (5 cartas)</span>
        <span className="font-mono text-lol-gold-400">Total: {total.toFixed(1)}</span>
      </div>

      {/* Barra Segmentada */}
      <div className="h-4 w-full rounded overflow-hidden flex bg-lol-stone-950 border border-lol-stone-700">
        {segments.map((seg, i) => (
          <div
            key={i}
            style={{
              width: `${seg.pctNum}%`,
              backgroundColor: seg.color,
            }}
            title={`${seg.label}: ${seg.pct}%`}
            className="h-full transition-all duration-300"
          />
        ))}
      </div>

      {/* Legenda com % */}
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 pt-1">
        {segments.map((seg, i) => (
          <div key={i} className="flex items-center gap-1.5 text-[11px] text-lol-stone-300">
            <span
              className="w-2.5 h-2.5 rounded-full flex-shrink-0"
              style={{ backgroundColor: seg.color }}
            />
            <span className="truncate">{seg.label}:</span>
            <span className="font-mono font-semibold text-lol-gold-300">{seg.pct}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}
