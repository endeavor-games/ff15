"use client";

import { RANKED_TIERS } from "@/lib/tiers";
import { useT } from "./I18n";

const TIERS = Object.values(RANKED_TIERS).filter((tier) => tier.id !== "BLIND");

export function TierList() {
  const t = useT();
  return (
    <ul className="mt-6 grid grid-cols-3 gap-x-6 gap-y-8 sm:grid-cols-5">
      {TIERS.map((tier) => (
        <li key={tier.id} className="text-center leading-snug">
          {/* eslint-disable-next-line @next/next/no-img-element -- já em WebP no tamanho de uso */}
          <img src={`/img/frames/${tier.frame}.webp`} alt="" loading="lazy" className="mx-auto w-full max-w-[110px]" />
          <span className="mt-2 block text-lol-gold-100">{t.tiers[tier.id]}</span>
          {t.card.ratingRange(tier.minOverall, tier.maxOverall)}
        </li>
      ))}
    </ul>
  );
}
