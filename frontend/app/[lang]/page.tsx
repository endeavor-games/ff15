import type { Card } from "@/lib/types";
import { HomeCards } from "@/components/HomeCards";
import { LocalLink } from "@/components/I18n";
import { dict } from "@/lib/i18n";
import type { Lang } from "@/lib/i18n/lang";

const season = { season_year: 2024, season_split: "Ano" };

// Cópia das cartas da API, para a página abrir sem depender do servidor.
const CARDS: Card[] = [
  { ...season, player_season_id: 98, handle: "Faker", role: "MID", overall: 78.5, cohort_size: 17, team_name: "T1", region_code: "KR", country: "KR", league: "LCK" },
  { ...season, player_season_id: 79, handle: "Chovy", role: "MID", overall: 99.0, cohort_size: 17, team_name: "Gen.G", region_code: "KR", country: "KR", league: "LCK" },
  { ...season, player_season_id: 640, handle: "Caps", role: "MID", overall: 82.2, cohort_size: 12, team_name: "G2 Esports", region_code: "EU", country: "DK", league: "LEC" },
];

export default async function HomePage({ params }: { params: Promise<{ lang: string }> }) {
  // O layout já recusou outro valor.
  const t = dict((await params).lang as Lang);
  return (
    <div
      className="flex-1"
      style={{
        background:
          "linear-gradient(90deg, #3fc1e01f, transparent 35%, transparent 65%, #e8574f1f), linear-gradient(#010a13cc, #010a13cc), url(/img/rift.webp) center / cover",
      }}
    >
      <div className="mx-auto w-full max-w-[1280px] px-[18px] py-10 md:px-12 lg:py-20">
        <div className="grid items-center gap-x-16 gap-y-12 lg:grid-cols-[5fr_7fr]">
          <div>
            <h1 className="text-[32px] font-bold leading-[1.15] text-lol-gold-100 md:text-5xl md:leading-[1.15]">
              {t.home.title}
            </h1>
            <p className="mt-5 max-w-[46ch] text-lg">
              {t.home.intro}
            </p>
            <LocalLink href="/manager" className="btn mt-8 inline-block">
              {t.home.start}
            </LocalLink>
          </div>
          {/* No celular cabem duas cartas com o texto ainda legível. */}
          <ul className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:gap-7">
            <HomeCards cards={CARDS} />
          </ul>
        </div>
        <ul className="mt-16 max-w-[760px] text-[17px]">
          <li className="border-t border-lol-gold-500/40 py-4">
            <LocalLink href="/simulation" className="text-link">
              {t.nav.quick}
            </LocalLink>
            : {t.home.quickText}
          </li>
          <li className="border-t border-lol-gold-500/40 py-4">
            <LocalLink href="/leagues" className="text-link">
              {t.nav.leagues}
            </LocalLink>
            : {t.home.leaguesText}
          </li>
        </ul>
      </div>
    </div>
  );
}
